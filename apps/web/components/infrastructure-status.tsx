"use client";

import { useQuery } from "@tanstack/react-query";
import { Activity } from "lucide-react";
import { Card } from "@/components/ui/card";
import { applicationEnvironment, checkApi } from "@/lib/health";

export function InfrastructureStatus() {
  const api = useQuery({
    queryKey: ["api-health"],
    queryFn: ({ signal }) => checkApi(signal),
    retry: false,
    refetchInterval: 15000,
  });

  return (
    <Card className="p-6 sm:p-8" aria-labelledby="status-title">
      <div className="mb-5 flex items-center gap-3">
        <Activity aria-hidden="true" size={20} />
        <h2 id="status-title" className="text-lg font-semibold">
          Infrastructure status
        </h2>
      </div>
      <dl className="divide-y divide-border">
        <div className="flex justify-between gap-4 py-3">
          <dt>Frontend</dt>
          <dd>Ready</dd>
        </div>
        <div className="flex justify-between gap-4 py-3">
          <dt>Backend</dt>
          <dd aria-live="polite">
            {api.isPending ? "Checking…" : api.isSuccess ? "Connected" : "Unavailable"}
          </dd>
        </div>
        <div className="flex justify-between gap-4 py-3">
          <dt>Environment</dt>
          <dd>{applicationEnvironment}</dd>
        </div>
      </dl>
    </Card>
  );
}
