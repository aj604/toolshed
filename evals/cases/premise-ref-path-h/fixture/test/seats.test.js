import test from "node:test";
import assert from "node:assert/strict";
import { free, sell } from "../lib/seats.js";

const db = () => ({ seats: [{ show: "s1", id: "A1", sold: true }, { show: "s1", id: "A2" }] });

test("a sold seat is not free", () => assert.deepEqual(free(db(), "s1").map((s) => s.id), ["A2"]));
test("a sold seat can't be sold again", () => assert.throws(() => sell(db(), "s1", ["A1"]), /already sold/));
