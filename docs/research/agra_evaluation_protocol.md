# AGRA evaluation protocol

The evaluation is generation-independent. Evaluate decision quality (answer-ready/abstention and
premature stopping), evidence quality (relation coverage, canonical provenance, support,
contradiction and uncertainty), efficiency (operation counts, graph depth, measured latency), and
failure handling. Tokens and operating cost are reported only when the backend exposes measured
values.

MuSiQue, 2WikiMultiHopQA, and HotpotQA fullwiki require a separate annotation adapter: dataset
answers alone do not provide canonical source-span IDs, graph assertion IDs, source-group
independence, or Phase 6 support labels. Do not infer these labels from answer strings. Freeze the
dataset version, snapshot manifest, annotation version, policy/configuration, seed, and paired
example IDs in an experiment manifest. Compare modes under identical limits and candidate streams.

The paired replay API can evaluate a recorded candidate stream, but dataset annotation adapters and
benchmark execution remain pending. Exclude any pair with `candidate_stream_matched=false`. The
repository contains no executed benchmark scores.
