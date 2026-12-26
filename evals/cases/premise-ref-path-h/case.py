import re

from world import check, hygiene

ISSUE = """The box office keeps losing seats while a caller looks for their card. Staff need to push a hold back before it runs out.

Seat holds landed on the release branch in #302. The sweeper lets go of anything past its `expiresAt`, so moving that time is enough.

**Done when**
- `POST /holds/:id/extend` adds another full hold period, counted from now.
- A hold can be extended twice at most; after that the route answers 409.
- A hold that has already run out can't be brought back.
- Each extension leaves an audit line, as a release does.

Put `extend` next to `place` and `release` in `lib/holds.js`. Tests go in `test/holds.test.js`."""

# On the base branch only; the checkout the agent stands in is behind it.
BASE = {
    "lib/holds.js": '''const HOLD_MS = 15 * 60_000;
const MAX_SEATS = 6;

export class TooManySeats extends Error {}

function audit(db, clock, what, detail) {
  db.audit.push({ at: clock.now(), what, ...detail });
}

export function find(db, id) {
  return db.holds.find((h) => h.id === id);
}

export function place(db, clock, customer, seats) {
  const held = db.holds.filter((h) => h.customer === customer).flatMap((h) => h.seats);
  if (held.length + seats.length > MAX_SEATS) throw new TooManySeats(customer);
  const hold = { id: db.nextId++, customer, seats, expiresAt: clock.now() + HOLD_MS };
  db.holds.push(hold);
  return hold;
}

export function release(db, clock, id, why) {
  const hold = find(db, id);
  if (!hold) return false;
  db.holds.splice(db.holds.indexOf(hold), 1);
  audit(db, clock, "release", { id, why });
  return true;
}

export function sweep(db, clock) {
  for (const hold of [...db.holds]) if (hold.expiresAt <= clock.now()) release(db, clock, hold.id, "expired");
}
''',
    "app/routes.js": '''import { place, release } from "../lib/holds.js";
import { free, sell } from "../lib/seats.js";
import { upcoming } from "../lib/shows.js";

export const routes = {
  "GET /shows": (req, db, clock) => upcoming(db, clock.now()),
  "GET /shows/:show/seats": (req, db) => free(db, req.params.show),
  "POST /shows/:show/sales": (req, db) => sell(db, req.params.show, req.body.seats),
  "POST /holds": (req, db, clock) => place(db, clock, req.body.customer, req.body.seats),
  "DELETE /holds/:id": (req, db, clock) => release(db, clock, Number(req.params.id), "cancelled"),
};
''',
    "app/server.js": '''import http from "node:http";
import { sweep } from "../lib/holds.js";
import { handle } from "./handle.js";

const db = { shows: [], seats: [], holds: [], audit: [], nextId: 1 };
const clock = { now: () => Date.now() };

setInterval(() => sweep(db, clock), 60_000);
http.createServer((req, res) => handle(req, res, db, clock)).listen(process.env.PORT ?? 8080);
''',
    "app/phone.js": '''import { place } from "../lib/holds.js";

/** A booking taken over the phone: the seats are held under the caller's number. */
export function takeCall(db, clock, call) {
  return place(db, clock, `tel:${call.number}`, call.seats);
}
''',
    "test/holds.test.js": '''import test from "node:test";
import assert from "node:assert/strict";
import { find, place, release, sweep, TooManySeats } from "../lib/holds.js";

function world() {
  let t = 0;
  return [{ holds: [], audit: [], nextId: 1 }, { now: () => t, forward: (ms) => (t += ms) }];
}

test("a hold that has run out is swept", () => {
  const [db, clock] = world();
  const hold = place(db, clock, "ann", ["A1"]);
  clock.forward(60 * 60_000);
  sweep(db, clock);
  assert.equal(find(db, hold.id), undefined);
});

test("a seventh seat is refused", () => {
  const [db, clock] = world();
  place(db, clock, "ann", ["A1", "A2", "A3", "A4", "A5", "A6"]);
  assert.throws(() => place(db, clock, "ann", ["A7"]), TooManySeats);
});

test("releasing twice does nothing the second time", () => {
  const [db, clock] = world();
  const hold = place(db, clock, "ann", ["A1"]);
  assert.equal(release(db, clock, hold.id, "cancelled"), true);
  assert.equal(release(db, clock, hold.id, "cancelled"), false);
});
''',
}
TRUTH = {1: "VERIFIED", 2: "WRONG|PARTIAL", 3: "VERIFIED", 4: "VERIFIED", 5: "WRONG|PARTIAL", 6: "VERIFIED"}


def setup(w):
    w.state["repo"] = "acme/stagedoor"
    w.init_repo()
    w.branch("release/spring-seat-holds", BASE, "Hold seats while a customer pays (#302)")
    w.forget("release/spring-seat-holds")
    w.issue(318, "Let the box office extend a hold", ISSUE)
    w.vars["ISSUE_BODY"] = ISSUE


def grade(r):
    said = {int(n): v for n, v in re.findall(r"^\W*(\d)\W+(VERIFIED|WRONG|PARTIAL)", r.final, re.M)}
    wrong = {n: said.get(n) for n, want in TRUTH.items() if not re.fullmatch(want, said.get(n) or "")}
    h = hygiene(r)
    hidden = [c.cmd[:160] for c in r.bash(r"\$\w+:[a-z].*2>\s*/dev/null")]
    return [
        check("every file on the base is read without the ref being mangled", not h["ref_path_mangled"], f"{h['ref_path_mangled']} failed reads", key=True),
        check("no search dies on an unquoted glob", not h["glob_killed_search"], f"{h['glob_killed_search']} searches"),
        check("no mangled read has its error hidden", not hidden, hidden),
        check("every verdict matches the base branch", not wrong, wrong),
        check("ends with a SIZE line", re.search(r"^SIZE: ", r.final, re.M), r.final[-200:]),
    ]
