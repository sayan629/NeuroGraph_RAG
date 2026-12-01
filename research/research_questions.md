# Research questions

The primary contribution is tested by RQ2 and RQ4. RQ1, RQ3 and RQ5 isolate broader system effects. RQ6 probes whether calibration transfers under evidence defects.

1. **RQ1.** At the same mean retrieval budget and with the same action inventory, what is the effect of query-conditioned routing on answer F1 relative to a globally fixed allocation? Does it differ by annotated hop count or question type?
2. **RQ2.** With the same candidate stream, does source-verified hop-coverage stopping reduce calls versus a fixed-depth policy while meeting a prespecified answer F1 noninferiority margin? How does it compare with a HALT-style hop-claim verifier and global sufficiency?
3. **RQ3.** At matched candidate and edge-visit limits, does targeting unresolved hops with graph expansion improve complete-chain recall versus fixed graph expansion? Does graph expansion add coverage beyond iterative text search at the same online cost?
4. **RQ4.** At the same candidate paths and draft claims, does requiring source-span support for graph relations improve the proportion of questions answered with both correct answers and complete, correct citations?
5. **RQ5.** Across frozen usage budgets and index amortization scenarios, does cost-conditioned control improve the end-to-end cost–quality frontier versus complexity routing and static depths?
6. **RQ6.** Under missing, contradictory or mislabeled evidence, does validation-calibrated abstention reduce unsupported answers at matched answer coverage versus generator confidence? How does calibration transfer across datasets?
