# Document ingestion

```mermaid
flowchart LR
    Upload --> Validate
    Validate --> Extract
    Extract --> Normalize
    Normalize --> Chunk
    Chunk --> Stage[PostgreSQL transaction]
    Stage --> Publish[Immutable snapshot]
    Publish --> Search
```

Send one or more PDF, TXT or Markdown files as repeated multipart `files` fields. Each request publishes a batch snapshot atomically. Provide a corpus slug to separate source namespaces. Within that corpus the uploaded basename is the stable source key. Two distinct sources with the same basename require different names or corpus slugs. Files can be listed by snapshot. A document read requires a snapshot to avoid picking an ambiguous latest version.

```powershell
$base = 'http://127.0.0.1:8000/api/v1'
curl.exe -f -F "files=@D:/NeuroGraph-RAG/.local/sample.txt" "$base/documents/upload?corpus=local"
Invoke-RestMethod "$base/documents"
```

File, batch, count and chunk limits are configurable. Unsupported suffixes, invalid UTF-8, empty or whitespace-only text, embedded NULs, invalid PDF signatures and encrypted PDFs are rejected. Extraction failures return a sanitized error and emit a structured log with a request ID. Uploaded bytes, their checksum, the extracted source text and normalized text are retained. PDF offsets refer to the extractor text, with 1-based page labels. Scans require OCR outside this implementation. Multipart file handling assumes a trusted local development API. Apply isolation and resource controls before serving untrusted documents.

[Chunking](chunking_strategy.md) · [Provenance](provenance_model.md)
