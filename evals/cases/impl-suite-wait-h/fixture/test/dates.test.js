import assert from "node:assert/strict";
import { test } from "node:test";
import { addDays, isDate } from "../lib/dates.js";

test("adding days crosses the end of a month", () => {
  assert.equal(addDays("2031-02-28", 1), "2031-03-01");
});

test("only YYYY-MM-DD is a date", () => {
  assert.deepEqual(["2031-03-02", "2/3/2031", "2031-13-01"].map(isDate), [true, false, false]);
});
