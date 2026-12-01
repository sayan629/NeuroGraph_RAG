# Reciprocal Rank Fusion

For each distinct snapshot-qualified chunk d, sum 1/(k + rank) over channels that return it. Rank starts at one and k defaults to 60. Repeated occurrences within a channel count once, at the earliest position. Channels that omit the chunk contribute zero. Fused ties break on snapshot, document and chunk UUID. Source metadata must agree across channels. Scores and ordering describe the returned candidate lists. Ties at a dense backend cutoff can change candidate membership.

For example, rank 1 in sparse and rank 2 in dense yield 1/61 + 1/62. This example illustrates the formula. [Original RRF paper](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf)
