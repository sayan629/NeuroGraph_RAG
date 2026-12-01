import { loadEnvConfig } from "@next/env";
import type { NextConfig } from "next";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../..", import.meta.url));
loadEnvConfig(root, process.env.NODE_ENV === "development");

const config: NextConfig = { turbopack: { root }, transpilePackages: ["@neurograph/shared-types"] };
export default config;
