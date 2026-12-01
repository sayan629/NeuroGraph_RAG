# AGRA decision flow

```mermaid
flowchart TD
    Q["Query and frozen corpus, graph, budget and horizon"] --> I{"Admit bounded analysis?"}
    I -->|No| Z["ABSTAIN with recorded reason"]
    I -->|Yes| A["Analyze complexity, scope and mandatory hops"]
    A --> S["Refresh witness scores, conflicts and uncertainty"]
    S --> X{"Deadline blocks delivery?"}
    X -->|Yes| Z
    X -->|No| F{"Current draft passes release gate?"}
    F -->|Yes| Y["ANSWER with checked citations"]
    F -->|No| K{"Useful feasible operation remains?"}
    K -->|No| Z
    K -->|Yes| R["RETRIEVE and reserve selected operation"]
    R --> C{"Reference action priority"}
    C --> T["Dense, BM25 or hybrid search"]
    C --> G["Expand graph and resolve original pointers"]
    C --> V["Verify original spans and hop bundles"]
    C --> E["Rerank evidence"]
    C --> D["With eligible witness, draft and check citations"]
    T --> B["Debit work, advance round and update state"]
    G --> B
    V --> B
    E --> B
    D --> B
    B --> S
```

Every pass through an operation consumes one round, whether the result changes evidence or fails. Graph expansion may make spans available. Verification applies qualified verdicts to those spans before an edge can serve as evidence. The pre-draft gate applies inside action feasibility and the release gate is reevaluated at the top of the loop. [Detailed pseudocode](../../research/agra_pseudocode.md)
