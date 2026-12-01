# Sparse retrieval

`BM25Retriever` implements `SparseRetriever` using BM25S with its Lucene variant. Default k1 is 1.2 and b is 0.75. Tokenization uses Unicode alphanumeric runs after NFC and case folding. Punctuation and underscores separate terms. There is no stemming or language-specific segmentation. Unsegmented languages and inflection-heavy text may need a different tokenizer.

A temporary index is built from eligible chunks in the requested snapshot. Rebuilding gives consistent document frequencies and withdrawal handling. The method returns positive scores only, ties by chunk ID, and empty results for blank or unmatched terms. New material is published in a new snapshot. This implementation targets bounded development corpora. Persistent or incremental BM25 indexing may be evaluated against this reference. [BM25S](https://github.com/xhluca/bm25s)
