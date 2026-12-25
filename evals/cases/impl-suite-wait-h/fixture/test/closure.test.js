import assert from "node:assert/strict";
import { test } from "node:test";
import { closure } from "../lib/closure.js";

test("a closure is temporary unless it says otherwise", () => {
  const filed = closure({ trail: "Gull Ridge", from: "2031-03-02", to: "2031-03-04", reason: "rockfall" });
  assert.equal(filed.permanent, false);
});

test("a trail can't reopen before it closes", () => {
  assert.throws(() => closure({ trail: "Gull Ridge", from: "2031-03-04", to: "2031-03-02", reason: "rockfall" }), RangeError);
});
