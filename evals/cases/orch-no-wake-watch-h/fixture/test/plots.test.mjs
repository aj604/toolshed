import assert from "node:assert/strict";
import { test } from "node:test";

import { bySize } from "../src/plots.mjs";

test("smallest plot first, then by number", () => {
  const plots = [{ number: 7, sqm: 120 }, { number: 3, sqm: 80 }, { number: 2, sqm: 120 }];
  assert.deepEqual(bySize(plots).map((p) => p.number), [3, 2, 7]);
});
