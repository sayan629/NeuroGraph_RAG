export interface Document {
  id: string;
  title: string;
  snapshot_revision: string;
}

export interface DocumentChunk {
  id: string;
  document_id: string;
  snapshot_revision: string;
  text: string;
}

export type SourceSpan = {
  document_id: string;
  chunk_id: string;
  snapshot_revision: string;
} & ({ start_char: number; end_char: number } | { start_char: null; end_char: null });

export interface GraphEntity {
  id: string;
  label: string;
}

export interface GraphRelation {
  id: string;
  subject_id: string;
  predicate: string;
  object_id: string;
  qualifiers: Record<string, string>;
  sources: SourceSpan[];
  extraction_score: number | null;
}

export type Budget = Record<string, number>;

export interface RetrievalRequest {
  query: string;
  budget: Budget;
  max_rounds: number;
}

export interface ClaimCitation {
  claim: string;
  sources: [SourceSpan, ...SourceSpan[]];
}

export type RetrievalResponse =
  | { decision: "ANSWER"; answer: string; citations: [ClaimCitation, ...ClaimCitation[]] }
  | { decision: "RETRIEVE"; action: string }
  | { decision: "ABSTAIN"; reason: string };

export interface Experiment {
  id: string;
  configuration_revision: string;
}

export interface AlgorithmExecution {
  id: string;
  experiment_id: string | null;
  round: number;
  remaining_budget: Budget;
  outcome: RetrievalResponse;
}

export interface ApiLiveness {
  status: "ok";
  service: "api";
}
