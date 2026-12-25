import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";

import { read } from "../src/feed.mjs";

test("reads the departures of a feed", () => {
  const file = join(mkdtempSync(join(tmpdir(), "feed-")), "feed.json");
  const row = { stop: "Mill Road", route: "N4", headsign: "Airport", departure: "22:10:00" };
  writeFileSync(file, JSON.stringify({ day: "2026-12-01", departures: [row] }));
  assert.deepEqual(read(file), [row]);
});
