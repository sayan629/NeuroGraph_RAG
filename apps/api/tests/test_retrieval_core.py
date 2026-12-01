import io
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from app.services.chunking import ChunkingConfig, chunk_document
from app.services.documents import InvalidDocument, extract_document
from app.services.embeddings import (
    EmbeddingConfig,
    EmbeddingUnavailable,
    SentenceTransformerEmbeddings,
)
from app.services.evaluation import evaluate_ranking
from app.services.retrievers import BM25Retriever, RankedChunk, ReciprocalRankFusion


def pdf_bytes() -> bytes:
    writer = PdfWriter()
    for word in ("First", "Second"):
        page = writer.add_blank_page(width=200, height=200)
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {
                NameObject("/Font"): DictionaryObject({NameObject("/F1"): font}),
            }
        )
        stream = DecodedStreamObject()
        stream.set_data(f"BT /F1 12 Tf 10 10 Td ({word}) Tj ET".encode())
        page[NameObject("/Contents")] = stream
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


def test_unicode_overlap_and_repeated_text():
    original = "e\u0301\r\n😀repeat repeat repeat"
    doc = extract_document("source.txt", original.encode(), 1000)
    scope, document_id = uuid4(), uuid4()
    config = ChunkingConfig(size=7, minimum=5, maximum=7, overlap=2, mode="fixed")
    chunks = chunk_document(doc, scope, document_id, config)
    assert chunks[0].text == "é\n😀repe"
    assert chunks[0].sources[0].original_text == "e\u0301\r\n😀repe"
    assert chunks[1].document_start == chunks[0].document_end - 2
    assert len({chunk.chunk_id for chunk in chunks}) == len(chunks)
    for chunk in chunks:
        span = chunk.sources[0]
        assert original[span.source_start_offset : span.source_end_offset] == span.original_text
        assert doc.normalized_text[chunk.document_start : chunk.document_end] == chunk.text
        assert span.pointer.document_id == str(document_id)
        assert span.pointer.snapshot_revision == str(scope)
        assert span.pointer.end_char == len(chunk.text)
    assert [row.chunk_id for row in chunks] == [
        row.chunk_id for row in chunk_document(doc, scope, document_id, config)
    ]


def test_pdf_pages_and_markdown_sections():
    pdf = extract_document("example.pdf", pdf_bytes(), 20000)
    rows = chunk_document(pdf, uuid4(), uuid4(), ChunkingConfig())
    assert [(row.sources[0].page_number, row.text) for row in rows] == [(1, "First"), (2, "Second")]
    assert rows[1].sources[0].source_start_offset == len("First")
    markdown = extract_document(
        "example.md", b"# First\r\napple\n~~~\n# literal\n~~~\n## Next\nberry", 1000
    )
    rows = chunk_document(markdown, uuid4(), uuid4(), ChunkingConfig())
    assert [row.sources[0].heading for row in rows] == ["First", "Next"]
    assert "# literal" in rows[0].text


@pytest.mark.parametrize(
    ("name", "raw", "limit"),
    [
        ("file.bin", b"text", 10),
        ("bad.pdf", b"text", 10),
        ("empty.txt", b"", 20),
        ("blank.md", b"\r\n ", 20),
        ("bad.txt", b"\xff", 20),
        ("big.txt", b"abc", 2),
        ("nul.txt", b"a\x00", 20),
    ],
)
def test_invalid_documents(name, raw, limit):
    with pytest.raises(InvalidDocument):
        extract_document(name, raw, limit)


def test_embeddings_load_once_and_validate_shape(monkeypatch):
    calls = []

    class Model:
        def __init__(self, *args, **kwargs):
            calls.append(kwargs)
            assert kwargs["device"] == "cpu"

        def get_sentence_embedding_dimension(self):
            return 2

        def encode(self, texts, **kwargs):
            return SimpleNamespace(tolist=lambda: [[1.0, 0.0] for _ in texts])

    monkeypatch.setattr(
        "app.services.embeddings.import_module",
        lambda _: SimpleNamespace(SentenceTransformer=Model),
    )
    encoder = SentenceTransformerEmbeddings(EmbeddingConfig(dimension=2))
    assert encoder.embed_documents(["one", "two"]) == [[1, 0], [1, 0]]
    assert encoder.embed_query("three") == [1, 0]
    assert len(calls) == 1
    with pytest.raises(EmbeddingUnavailable):
        SentenceTransformerEmbeddings(EmbeddingConfig(dimension=3)).embed_query("one")


def test_bm25_and_rrf_keep_scores_and_provenance():
    scope = uuid4()
    doc = extract_document("test.md", b"# A\nneptune neptune\n# B\nvenus", 1000)
    a, b = chunk_document(doc, scope, uuid4(), ChunkingConfig())
    retriever = BM25Retriever([a, b])
    sparse = retriever.retrieve("NEPTUNE", 2)
    assert [item.chunk for item in sparse] == [a]
    assert retriever.retrieve("unseen", 2) == []
    assert retriever.retrieve(" ", 2) == []
    assert retriever.retrieve("neptune", 0) == []
    fusion = ReciprocalRankFusion(k=60)
    dense = [RankedChunk(b, 0.9), RankedChunk(b, 0.8), RankedChunk(a, 0.7)]
    first, second = fusion.fuse(dense, sparse, 2)
    assert first.chunk_id == a.chunk_id
    assert first.fused_score == pytest.approx(1 / 62 + 1 / 61)
    assert second.fused_score == pytest.approx(1 / 61)
    assert first.dense_score == 0.7 and first.sparse_score == sparse[0].score
    assert first.sources == a.sources and first.original_text == a.sources[0].original_text
    assert fusion.fuse([], [], 5) == []


def test_metrics_on_toy_ranking():
    result = evaluate_ranking(["a", "a", "b"], {"a": 2, "b": 1, "c": 1}, 3)
    assert result.relevant_returned == 2
    assert result.precision == pytest.approx(2 / 3)
    assert result.recall == pytest.approx(2 / 3)
    assert result.reciprocal_rank == 1
    assert 0 < result.ndcg < 1
