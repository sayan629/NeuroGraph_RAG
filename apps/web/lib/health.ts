import type { ApiLiveness } from "@neurograph/shared-types";
import { z } from "zod";

const healthSchema = z.object({ status: z.literal("ok"), service: z.literal("api") });
const baseUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

export const applicationEnvironment = process.env.NEXT_PUBLIC_APP_ENV ?? "development";

export async function checkApi(signal: AbortSignal): Promise<ApiLiveness> {
  const url = new URL("/api/v1/health", baseUrl);
  const response = await fetch(url, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(5000)]),
  });
  if (!response.ok) {
    throw new Error("API health check failed");
  }
  return healthSchema.parse(await response.json());
}
