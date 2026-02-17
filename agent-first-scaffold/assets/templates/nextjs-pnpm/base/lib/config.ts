import { z } from "zod";

const runtimeSchema = z.object({
  appName: z.string().min(1),
});

export type RuntimeConfig = z.infer<typeof runtimeSchema>;

export function parseRuntimeConfig(input: unknown): RuntimeConfig {
  return runtimeSchema.parse(input);
}
