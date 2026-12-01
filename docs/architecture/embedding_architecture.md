# Embedding architecture

The optional `embedding` extra loads Sentence Transformers on CPU, once per API process and encoder configuration. The default model is `sentence-transformers/all-MiniLM-L6-v2` at revision `c9745ed1d9f207416be6d2e6f8de32d1f16199bf`, with 384 dimensions, cosine distance, normalized vectors and batch size 32. Document and query vectors share configuration. Use the Transformers Python tokenizer path for the hosted CPU text encoder. Tokenizer mode is part of the collection identity to isolate results from other tokenization profiles. Windows defaults OMP_NUM_THREADS and MKL_NUM_THREADS to one when loading the encoder. Set these variables before starting the API to override the CPU thread budget. Vector count, dimension and finiteness are checked. Sentence Transformers may truncate inputs past the model token limit. Evaluate the chunk profile against the selected tokenizer before comparing quality.

```powershell
uv sync --project apps/api --locked --extra embedding --python 3.12
$env:HF_HOME = "$PWD/.local/huggingface"
# Allow downloads deliberately while warming this cache.
$env:RETRIEVAL_EMBEDDING__LOCAL_FILES_ONLY = 'false'
```

A default configuration uses local files only and the model is loaded lazily on the first dense query. After the initial successful dense query the cache can be used offline by restoring the setting to true. Set `HF_HOME` consistently for the server process. Configure model, immutable revision, dimension and normalization together. A change creates a different Qdrant collection and new embedding IDs. Collections are lazily reconciled against the active canonical chunk set. [Upstream model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
