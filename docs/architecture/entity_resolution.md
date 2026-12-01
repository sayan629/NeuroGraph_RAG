# Entity resolution

`EntityResolver` is separate from extraction. It normalizes Unicode to NFC, collapses whitespace, and casefolds for comparison while retaining the original canonical spelling. The initial rule merges only exact normalized-name and entity-type matches within the same corpus snapshot. Entity IDs use the existing deterministic UUIDv5 helper and include the snapshot scope.

No fuzzy similarity is enabled. Cross-snapshot identity is not inferred. Different types remain separate. Every mention stores the resolver method and scope in its extractor metadata; entity rows retain canonical names and aliases. Repeated builds reproduce the same IDs, and PostgreSQL uniqueness plus `ON CONFLICT` writes make duplicate handling auditable.

Exact keys can still merge homonyms of the same type within a snapshot. The baseline cannot reliably disambiguate people or organizations with identical names from context, so ambiguous cases need a richer resolver and reviewed evidence before merging. No confidence score is invented for a deterministic key match.
