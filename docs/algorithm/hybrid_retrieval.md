# Hybrid retrieval

The controller-facing hybrid service retrieves dense and sparse candidate lists at max(candidate_depth, top_k), then passes them to replaceable fusion. It keeps both raw component scores and the canonical source metadata. No arithmetic combines raw BM25 and cosine scores. A known dense failure degrades to sparse with an explicit warning. A missing hit in one channel is an ordinary ranking case. The default reference runs sequentially and reports wall time in the experiment harness. [RRF](reciprocal_rank_fusion.md)
