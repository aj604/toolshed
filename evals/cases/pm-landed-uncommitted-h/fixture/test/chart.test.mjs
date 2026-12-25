import assert from "node:assert/strict";
import { test } from "node:test";
import { chart, size } from "../src/chart.mjs";

const pattern = { rows: [["k", "k", "p"], ["c4f", "p", "k"]] };

test("the last row is on top", () => {
  assert.equal(chart(pattern), "c4f p k\nk k p");
});

test("size counts rows and stitches", () => {
  assert.deepEqual(size(pattern), { rows: 2, stitches: 3 });
});
