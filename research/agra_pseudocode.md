# AGRA pseudocode

Each call to EXECUTE is one bounded controller round. Admission and the round-zero state obey the resource contract in the [formal model](mathematical_formulation.md).

```text
AGRA(q, D, G, P, B, T, frozen configuration):
    Validate the query and frozen snapshots.
    Reserve terminal emission, initialize deadline and resource counters.
    If bounded initial analysis is infeasible:
        return ABSTAIN with admission-budget reason
    Analyze entities, constraints, routing features and nonempty candidate plans.
    Charge analysis and initialize state, empty evidence, empty graph, and t = 0.
    Record decomposition failure explicitly if no plan was produced.

    Repeat:
        Refresh derived scores from recorded verdicts and the bounded witness pool.
        Resolve only documented entity, time and scope differences.
        If deadline blocks further response delivery:
            return ABSTAIN through the deadline handler
        If a current checked draft passes the release gate:
            return ANSWER with text and resolved citations

        Enumerate feasible nonterminal operations using current state.
        Remove actions that exceed the round limit, hard reservations,
            action-specific caps, corpus scope, or attempted-work rules.
        Select by the reference priorities and deterministic tie order.
        If no useful legal action exists:
            return ABSTAIN with primary reason and available scope information

        Emit internal RETRIEVE decision for the selected operation.
        Reserve its bounded work and record the attempt.

        Execute the selected operation under its reservation:
            Dense / sparse / hybrid:
                Run the chosen channels over permitted passages.
                Merge stable IDs, ranks and source groups.
            Graph expansion:
                Discover bounded neighbors and record visited edge IDs.
                Resolve relation provenance to source document and passage IDs.
                Fetch permitted original passages within the action allowance.
                Keep missing pointers distinct from negative verdicts.
            Verify:
                Check original spans, qualifiers and exact bindings.
                Score support, contradiction, insufficiency and uncertainty.
                Record verdicts for eligible relation and hop bundles.
            Rerank:
                Refresh context eligibility and record evidence ordering.
            Draft and check:
                Select one qualifying witness with locked tie order.
                Generate a private answer within the reserved context and token limits.
                Prepare citations from exact source IDs and offsets.
                Check claims, joint entailment, binding, conclusion and contradictions.
                Record accepted or rejected draft for the current epoch.

        Merge valid observations using the action's failure contract.
        Debit actual use, release unused reservation and increment t.
        Invalidate prior drafts after material evidence or binding changes.
        Update frontier, history, blockers and available scope signals.
```

A round that fails consumes its actual resources and advances the horizon. Timeout handling returns through the deadline handler if an action cannot finish. A final successful draft can pass the release gate at the next decision even if no rounds remain. A failed or unavailable operation never adds a supported verdict. Derived scoring uses bounded local computation reserved in admission or the originating operation. Verification requiring new model calls is scheduled explicitly. See the [decision flow](../docs/algorithm/algorithm_flow.md).
