import json,os
import sys
from pathlib import Path
from sqlalchemy import create_engine,select
from sqlalchemy.engine import make_url
from neo4j import GraphDatabase

sys.path.insert(0, str(Path(r"D:\NeuroGraph-RAG") / "apps" / "api"))

from app.db.document_store import DocumentStore
from app.db.graph_store import GraphProjectionStore
from app.models.documents import chunks,snapshots
from app.schemas.contracts import SourceSpan
from app.services.chunking import ChunkingConfig
from app.services.documents import ExtractedDocument,Section,digest

root=Path(r"D:\NeuroGraph-RAG")
engine=create_engine(make_url(os.environ["DATABASE_URL"]))
store=DocumentStore(engine)
text_value="Synthetic history citation fixture. It is not MuSiQue benchmark content."
raw=text_value.encode("utf-8")
doc=ExtractedDocument(filename="phase95-history-fixture.txt",media_type="text/plain",file_digest=digest(text_value),sections=(Section(text_value),))
summary=store.publish("phase95-synthetic-citation-fixture",[(doc,raw)],ChunkingConfig())[0]
with engine.connect() as conn:
    chunk=conn.execute(select(chunks.c.chunk_id,chunks.c.text).where(
        chunks.c.snapshot_revision==summary.snapshot_revision,
        chunks.c.document_id==summary.document_id).order_by(chunks.c.chunk_index)).first()
    assert chunk is not None
    assert conn.execute(select(snapshots.c.published_at).where(
        snapshots.c.snapshot_revision==summary.snapshot_revision)).scalar_one() is not None
pointer=SourceSpan(snapshot_revision=str(summary.snapshot_revision),document_id=str(summary.document_id),
    chunk_id=str(chunk.chunk_id),start_char=0,end_char=len(chunk.text))
assert store.resolve_span(pointer,summary.snapshot_revision)==chunk.text
assert store.withdraw(summary.document_id)
assert store.resolve_span(pointer,summary.snapshot_revision) is None
assert store.resolve_span(pointer,summary.snapshot_revision,include_withdrawn=True)==chunk.text
store.finish_cleanup(summary.document_id)
driver=GraphDatabase.driver(os.environ["NEO4J_URI"],auth=("neo4j",os.environ["NEO4J_PASSWORD"]))
with driver.session() as session:
    graph=GraphProjectionStore(driver,engine)
    done,failed=graph.synchronize(snapshot=summary.snapshot_revision,limit=100)
    assert (done,failed)==(1,0)
    assert graph.pending(snapshot=summary.snapshot_revision,limit=1)==[]
    assert session.run("MATCH (n) RETURN count(n) AS n").single()["n"]==0
driver.close();engine.dispose()
path=root/"reports"/"phase_9_5_isolated"/"integration_results.json"
result=json.loads(path.read_text(encoding="utf-8"))
result["tests"]["historical_citation_after_withdrawal_synthetic_fixture"]="passed"
result["counts"]["synthetic_fixture_citations_resolved_after_withdrawal"]=1
result["counts"]["synthetic_fixture_graph_nodes"]=0
path.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8")
print(json.dumps({"pre_withdrawal_resolution":"exact text","active_resolution_after_withdrawal":None,
    "historical_resolution_after_withdrawal":"exact text","synthetic_snapshot_only":True,
    "benchmark_snapshot_published":False,"neo4j_nodes":0},indent=2))
