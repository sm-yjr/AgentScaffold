import { describe, expect, it } from "vitest";

import { parseRuntimeConfig } from "../lib/config";

describe("parseRuntimeConfig", () => {
  it("accepts a valid runtime config", () => {
    const config = parseRuntimeConfig({ appName: "demo" });
    expect(config.appName).toBe("demo");
  });
});
