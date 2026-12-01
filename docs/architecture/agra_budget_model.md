# AGRA budget model

Default per-run limits are 8 iterations, 2 dense, 2 sparse, 2 hybrid, 3 graph expansions, 10
verification calls, graph depth 2, and 20 results per action. Hard maxima are configurable and are
clamped by `AGRASettings.effective_budget`; elapsed time can be configured up to 600 seconds.

Every attempted nonterminal action consumes one iteration and its reserved operation count.
Hybrid search reserves one hybrid, one dense, and one sparse call. A graph expansion is one service
call bounded by depth and result count. Verification consumes one relation-level operation.
Elapsed time is measured with a monotonic clock. Tokens and monetary cost are `null` because the
current integrations do not expose reliable measurements. No estimated cost is presented as actual.

These are initial operational defaults, not research-derived optimal budgets. They can be changed
through `AGRA_` environment settings or bounded request budgets.
