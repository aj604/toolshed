import test from "node:test";
import assert from "node:assert/strict";
import { csv } from "../lib/csv.js";

test("commas are quoted", () => assert.equal(csv([["a,b", 1]]), '"a,b",1'));
