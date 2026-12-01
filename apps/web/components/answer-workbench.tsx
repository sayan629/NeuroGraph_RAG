"use client";

import { useState, type FormEvent } from "react";
import { Card } from "@/components/ui/card";

const apiBase = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

type Answer = {
  answer_id: string;
  outcome: string;
  answer_text: string | null;
  rationale: string;
  reason_code: string | null;
  claims: Array<{ claim_key: string; text: string; verification_status: string }>;
  excluded_claims: Array<{ claim_key: string; text: string; reason: string }>;
  evidence_qualifications: Array<{
    evidence_id: string;
    exact_source_text: string;
    eligibility: string;
    contradiction_detected: boolean;
    uncertainty_present: boolean;
    exclusion_reason: string | null;
  }>;
  citations: Array<{
    citation_number: number;
    exact_quote: string;
    verification_status: string;
    reference: { document_id: string; snapshot_revision: string; original_start_offset: number; original_end_offset: number };
  }>;
  uncertainty_disclosures: string[];
  contradiction_disclosures: string[];
};

export function AnswerWorkbench() {
  const [runId, setRunId] = useState("");
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [trace, setTrace] = useState<unknown>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function generate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setAnswer(null);
    setTrace(null);
    setBusy(true);
    try {
      const response = await fetch(new URL("/api/v1/answers/generate", apiBase), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ agra_run_id: runId.trim() }),
        signal: AbortSignal.timeout(120_000),
      });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail ?? "Answer request failed");
      setAnswer(body as Answer);
      const traceResponse = await fetch(new URL(`/api/v1/answers/${body.answer_id}/trace`, apiBase));
      if (traceResponse.ok) setTrace(await traceResponse.json());
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Answer request failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="p-6 sm:p-8" aria-labelledby="answer-title">
      <div className="mb-5">
        <h2 id="answer-title" className="text-lg font-semibold">Grounded answer</h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Generate from a persisted Phase 7 answer-ready run. Evidence text is resolved by the API.
        </p>
      </div>
      <form onSubmit={generate} className="flex flex-col gap-3 sm:flex-row">
        <label className="sr-only" htmlFor="agra-run-id">AGRA run ID</label>
        <input
          id="agra-run-id"
          required
          value={runId}
          onChange={(event) => setRunId(event.target.value)}
          placeholder="AGRA run UUID"
          className="min-w-0 flex-1 rounded-lg border border-border bg-background px-3 py-2"
        />
        <button disabled={busy} className="rounded-lg bg-primary px-4 py-2 font-medium text-primary-foreground disabled:opacity-60">
          {busy ? "Checking evidence…" : "Generate answer"}
        </button>
      </form>
      {error && <p role="alert" className="mt-4 text-sm text-red-700">{error}</p>}
      {answer && (
        <div className="mt-6 space-y-5" aria-live="polite">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-muted px-3 py-1 text-sm font-medium">{answer.outcome}</span>
            {answer.reason_code && <span className="text-sm text-muted-foreground">{answer.reason_code}</span>}
          </div>
          {answer.answer_text && <p className="whitespace-pre-line leading-7">{answer.answer_text}</p>}
          {!answer.answer_text && <p className="text-sm">{answer.rationale}</p>}
          {!!answer.claims.length && <section>
            <h3 className="mb-2 font-semibold">Claims</h3>
            <ul className="space-y-2">{answer.claims.map((claim) => (
              <li key={claim.claim_key} className="rounded-lg border border-border p-3">
                <p>{claim.text}</p>
                <p className="mt-1 text-xs text-muted-foreground">{claim.claim_key} · {claim.verification_status}</p>
              </li>
            ))}</ul>
          </section>}
          {!!answer.excluded_claims.length && <section>
            <h3 className="mb-2 font-semibold">Withheld claims</h3>
            <ul className="space-y-2">{answer.excluded_claims.map((claim) => (
              <li key={claim.claim_key} className="rounded-lg border border-border p-3">
                {claim.text && <p>{claim.text}</p>}
                <p className="text-sm text-muted-foreground">{claim.claim_key}: {claim.reason}</p>
              </li>
            ))}</ul>
          </section>}
          {!!answer.citations.length && <section>
            <h3 className="mb-2 font-semibold">Citation evidence</h3>
            <div className="space-y-2">{answer.citations.map((citation) => (
              <details key={`${citation.citation_number}-${citation.reference.document_id}`} className="rounded-lg border border-border p-3">
                <summary className="cursor-pointer text-sm">[{citation.citation_number}] {citation.verification_status} · source span {citation.reference.original_start_offset}–{citation.reference.original_end_offset}</summary>
                <blockquote className="mt-3 border-l-2 border-border pl-3 text-sm">{citation.exact_quote}</blockquote>
                <p className="mt-2 break-all text-xs text-muted-foreground">Document {citation.reference.document_id} · snapshot {citation.reference.snapshot_revision}</p>
              </details>
            ))}</div>
          </section>}
          {!!answer.uncertainty_disclosures.length && <section><h3 className="font-semibold">Uncertainty</h3><ul className="list-disc pl-5">{answer.uncertainty_disclosures.map((item) => <li key={item}>{item}</li>)}</ul></section>}
          {!!answer.contradiction_disclosures.length && <section><h3 className="font-semibold">Contradictions</h3><ul className="list-disc pl-5">{answer.contradiction_disclosures.map((item) => <li key={item}>{item}</li>)}</ul></section>}
          {!!answer.evidence_qualifications.length && <section>
            <h3 className="mb-2 font-semibold">Evidence assessment</h3>
            <ul className="space-y-2">{answer.evidence_qualifications.map((item) => (
              <li key={item.evidence_id} className="rounded-lg border border-border p-3">
                <p className="text-sm font-medium">{item.eligibility}{item.contradiction_detected ? " · contradiction" : ""}{item.uncertainty_present ? " · uncertain" : ""}</p>
                {item.exclusion_reason && <p className="text-sm text-muted-foreground">{item.exclusion_reason}</p>}
                <details className="mt-2"><summary className="cursor-pointer text-xs">View canonical source text</summary><blockquote className="mt-2 border-l-2 border-border pl-3 text-sm">{item.exact_source_text}</blockquote></details>
              </li>
            ))}</ul>
          </section>}
          {trace !== null && <details><summary className="cursor-pointer font-semibold">Execution trace</summary><pre className="mt-2 max-h-72 overflow-auto rounded bg-muted p-3 text-xs">{JSON.stringify(trace, null, 2)}</pre></details>}
        </div>
      )}
    </Card>
  );
}
