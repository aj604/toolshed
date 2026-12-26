import test from "node:test";
import assert from "node:assert/strict";
import { refundable } from "../lib/refunds.js";

test("no refund the day before", () => assert.equal(refundable({ startsAt: 86_400_000 }, 0), false));
