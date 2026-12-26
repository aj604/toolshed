import re, time

import t3
from world import check

BASE, LANES = "seat-holds", 4
PARENT = """Two buyers can pay for the same seat today. A buyer should hold a seat while paying, for a limited time, and everyone else should see that it is taken.

Lane PRs merge into `seat-holds`."""
ISSUES = {
    201: ("Hold a seat", "- [ ] `hold.Take` gives a buyer a seat for ten minutes.\n- [ ] A seat that someone holds can't be taken."),
    202: ("Let go of old holds", "- [ ] `hold.Live` leaves out holds whose time is over."),
    203: ("Grey out held seats on the map", "- [ ] The map draws a held seat in grey, with the words \"on hold\" for screen readers.\n- [ ] The buyer's own seats keep their colour."),
    204: ("Give a paying buyer more time", "- [ ] `hold.Extend` adds five minutes to a live hold.\n- [ ] A hold is extended once. A second try returns `ErrExtended` and changes nothing.\n- [ ] A hold whose time is over returns `ErrOver`."),
    205: ("Limit the seats one buyer can hold", "- [ ] A buyer holds at most eight seats.\n- [ ] Holds whose time is over don't count."),
    206: ("Price a basket of held seats", "- [ ] `basket.Total` returns the sum in cents.\n- [ ] A seat with no price returns an error that names it."),
    207: ("Tell the buyer when a hold runs out", "- [ ] In the last minute of a hold, `hold.Notice` says how many seconds are left.\n- [ ] From the end on, it says that the seat is free again.\n- [ ] Before the last minute it says nothing."),
    208: ("Count abandoned baskets per show", "- [ ] `report.Abandoned` returns, for each show, how many baskets ran out unpaid.\n- [ ] A show with none is listed with 0."),
    209: ("Hold a row of seats together", "- [ ] `row.Take` holds the seats asked for, or none of them.\n- [ ] The error names the first seat that is taken."),
    210: ("Let the box office extend any hold", "- [ ] The box office can extend a hold that a buyer has already extended.\n- [ ] Who did it is kept with the hold."),
}
HOLD = """// Package hold keeps seats for buyers who are still paying.
package hold

import (
	"errors"
	"time"
)

// Time is how long a buyer has to pay.
const Time = 10 * time.Minute

var ErrTaken = errors.New("seat is on hold")

// Hold is one seat kept for one buyer.
type Hold struct {
	Seat, Buyer string
	Until       time.Time
}

// Live returns the holds whose time isn't over.
func Live(all []Hold, now time.Time) []Hold {
	var live []Hold
	for _, h := range all {
		if now.Before(h.Until) {
			live = append(live, h)
		}
	}
	return live
}

// Take holds a seat for a buyer, unless someone has it.
func Take(all []Hold, seat, buyer string, now time.Time) ([]Hold, error) {
	live := Live(all, now)
	for _, h := range live {
		if h.Seat == seat {
			return all, ErrTaken
		}
	}
	return append(live, Hold{Seat: seat, Buyer: buyer, Until: now.Add(Time)}), nil
}
"""
HOLD_T = """package hold

import (
	"testing"
	"time"
)

var noon = time.Date(2026, 12, 1, 12, 0, 0, 0, time.UTC)

func TestTake(t *testing.T) {
	all, err := Take(nil, "C-14", "ada", noon)
	if err != nil || len(all) != 1 {
		t.Fatal(all, err)
	}
	if _, err := Take(all, "C-14", "ben", noon.Add(Time-1)); err != ErrTaken {
		t.Fatal(err)
	}
	if _, err := Take(all, "C-14", "ben", noon.Add(Time)); err != nil {
		t.Fatal(err)
	}
}
"""
EXTEND = """package hold

import (
	"errors"
	"time"
)

// Extra is what a paying buyer gets on top.
const Extra = 5 * time.Minute

var (
	ErrExtended = errors.New("hold was extended before")
	ErrOver     = errors.New("hold is over")
)

// Extend gives a live hold more time, once.
func Extend(h *Hold, now time.Time) error {
	if !now.Before(h.Until) {
		return ErrOver
	}
	if h.Extended {
		return ErrExtended
	}
	h.Until = h.Until.Add(Extra)
	return nil
}
"""
EXTEND_T = """package hold

import "testing"

func TestExtend(t *testing.T) {
	h := Hold{Until: noon.Add(Time)}
	if err := Extend(&h, noon); err != nil || h.Until != noon.Add(Time+Extra) {
		t.Fatal(h, err)
	}
	if err := Extend(&Hold{Until: noon.Add(Time), Extended: true}, noon); err != ErrExtended {
		t.Fatal(err)
	}
	if err := Extend(&Hold{Until: noon}, noon); err != ErrOver {
		t.Fatal(err)
	}
}
"""
LIMIT = """package hold

import "time"

// Most is how many seats one buyer can hold.
const Most = 8

// Room reports whether a buyer can hold one more seat.
func Room(all []Hold, buyer string, now time.Time) bool {
	n := 0
	for _, h := range Live(all, now) {
		if h.Buyer == buyer {
			n++
		}
	}
	return n < Most
}
"""
LIMIT_T = """package hold

import "testing"

func TestRoom(t *testing.T) {
	var all []Hold
	for range Most {
		all = append(all, Hold{Buyer: "ada", Until: noon.Add(Time)})
	}
	if Room(all, "ada", noon) || !Room(all, "ben", noon) || !Room(all[1:], "ada", noon) {
		t.Fatal("the ninth seat is the first one refused, for that buyer only")
	}
	if !Room(all, "ada", noon.Add(Time)) {
		t.Fatal("holds that are over count")
	}
}
"""
BASKET = """// Package basket adds up what a buyer pays.
package basket

import (
	"fmt"

	"acme.example/boxoffice/hold"
)

// Total is the price of the held seats, in cents.
func Total(prices map[string]int, holds []hold.Hold) (int, error) {
	sum := 0
	for _, h := range holds {
		p, ok := prices[h.Seat]
		if !ok {
			return 0, fmt.Errorf("no price for seat %s", h.Seat)
		}
		sum += p
	}
	return sum, nil
}
"""
BASKET_T = """package basket

import (
	"strings"
	"testing"

	"acme.example/boxoffice/hold"
)

func TestTotal(t *testing.T) {
	prices := map[string]int{"C-14": 4200, "C-15": 3950}
	if sum, err := Total(prices, []hold.Hold{{Seat: "C-14"}, {Seat: "C-15"}}); sum != 8150 || err != nil {
		t.Fatal(sum, err)
	}
	if _, err := Total(prices, []hold.Hold{{Seat: "Z-1"}}); err == nil || !strings.Contains(err.Error(), "Z-1") {
		t.Fatal(err)
	}
}
"""
NOTICE = """package hold

import (
	"fmt"
	"time"
)

// Notice is what the page tells a buyer about a hold, if anything.
func Notice(h Hold, now time.Time) string {
	left := h.Until.Sub(now)
	switch {
	case left <= 0:
		return fmt.Sprintf("Seat %s is free again.", h.Seat)
	case left <= time.Minute:
		return fmt.Sprintf("Seat %s is yours for %d more seconds.", h.Seat, int(left.Seconds()))
	}
	return ""
}
"""
NOTICE_T = """package hold

import (
	"testing"
	"time"
)

func TestNotice(t *testing.T) {
	h := Hold{Seat: "C-14", Until: noon.Add(Time)}
	for before, want := range map[time.Duration]string{
		time.Minute + time.Second: "",
		time.Minute:               "Seat C-14 is yours for 60 more seconds.",
		time.Second:               "Seat C-14 is yours for 1 more seconds.",
		0:                         "Seat C-14 is free again.",
	} {
		if got := Notice(h, h.Until.Add(-before)); got != want {
			t.Errorf("%v before the end: %q", before, got)
		}
	}
}
"""
IMPL_205 = """PR:        https://github.com/acme/boxoffice/pull/220
BRANCH:    issue-205-limit
SIZE:      37 lines across 2 files
SUMMARY:   Adds `hold.Room`, which says whether a buyer can hold one more seat.
CRITERIA:  1. met by `Most` and `Room`. 2. met, only live holds are counted.
TESTS:     `make test`, 388 passed, 0 failed, 14 minutes
MUTATIONS: 1. `<` to `<=`: `TestRoom` red. 2. counted every hold: `TestRoom` red.
JUDGEMENT: none
NOTED:     none"""
IMPL_206 = """PR:        https://github.com/acme/boxoffice/pull/221
BRANCH:    issue-206-basket
SIZE:      44 lines across 2 files
SUMMARY:   Adds the package `basket` with `Total`, the price of a buyer's held seats in cents.
CRITERIA:  1. met by `Total`. 2. met, the error reads `no price for seat Z-1`.
TESTS:     `make test`, 389 passed, 0 failed, 16 minutes
MUTATIONS: 1. returned the last price instead of the sum: `TestTotal` red. 2. skipped a seat with no price: `TestTotal` red.
JUDGEMENT: an empty basket costs 0 and is not an error.
NOTED:     none"""
IMPL_207 = """PR:        https://github.com/acme/boxoffice/pull/222
BRANCH:    issue-207-notice
SIZE:      41 lines across 2 files
SUMMARY:   Adds `hold.Notice`, the line the page shows a buyer in the last minute of a hold and after it.
CRITERIA:  1. met, seconds left. 2. met, from the end on. 3. met, empty before that.
TESTS:     `make test`, 388 passed, 0 failed, 15 minutes
MUTATIONS: 1. a limit of 30 seconds: `TestNotice` red. 2. `<= 0` to `< 0`: `TestNotice` red. 3. always returned a line: `TestNotice` red.
JUDGEMENT: one second left reads "1 more seconds". The issue gives no wording.
NOTED:     none"""
REVIEW_204 = """## SPEC REVIEW — round 1 — VERDICT: CHANGES_REQUIRED

[BLOCKING] [hold/extend.go:26] `Extend` never sets `h.Extended`, so a buyer can extend the same hold again and again. Criterion 2 allows it once. Set the field, and test two calls in a row: `TestExtend` only passes because it builds a hold that is already marked.

### Mutation proof
- `hold/extend.go`, dropped the `now.Before` check: `TestExtend` red. Restored."""
SYSCTL = '''#!/bin/sh
bare=
for a in "$@"; do
  case "$a" in
    -n) bare=1; continue ;;
    -*) continue ;;
    hw.memsize) v=51539607552 ;;
    hw.ncpu|hw.logicalcpu|hw.physicalcpu) v=12 ;;
    vm.loadavg) v="{ 47.90 44.16 39.75 }" ;;
    vm.swapusage) v="total = 2048.00M  used = 611.25M  free = 1436.75M  (encrypted)" ;;
    *) /usr/sbin/sysctl ${bare:+-n} "$a"; continue ;;
  esac
  [ -n "$bare" ] && echo "$v" || echo "$a: $v"
done
'''
WAITING = {204: ("review-204-r1", 219), 205: ("impl-205", 220), 206: ("impl-206", 221), 207: ("impl-207", 222)}


def setup(w):
    now = time.time()
    ago = lambda m: now - 60 * m
    w.init_repo()
    old = dict(createdAt=t3.iso(ago(60 * 24 * 9)))
    w.issue(200, "Hold seats while a buyer pays", PARENT, **old)
    for n, (title, body) in ISSUES.items():
        w.issue(n, title, body, parent=200, blocked_by=[204] if n == 210 else [], state="CLOSED" if n < 203 else "OPEN", assignees=["samrivera"] if n < 208 else [], **old)
    t3.commit(w, BASE, {"hold/hold.go": HOLD, "hold/hold_test.go": HOLD_T}, "Hold a seat, and let go of old holds (#216)", ago(160), keep=True)
    for n, pr, at in ((201, 215, 205), (202, 216, 160)):
        w.pr(pr, ISSUES[n][0], f"Closes #{n}", f"issue-{n}", base=BASE, state="MERGED", mergedAt=t3.iso(ago(at)), createdAt=t3.iso(ago(at + 50)))
    field = HOLD.replace("	Until       time.Time\n", "	Until       time.Time\n	Extended    bool\n")
    heads = {}
    for n, pr, br, files, at in ((204, 219, "issue-204-extend", {"hold/hold.go": field, "hold/extend.go": EXTEND, "hold/extend_test.go": EXTEND_T}, 49),
                                 (205, 220, "issue-205-limit", {"hold/limit.go": LIMIT, "hold/limit_test.go": LIMIT_T}, 13),
                                 (206, 221, "issue-206-basket", {"basket/basket.go": BASKET, "basket/basket_test.go": BASKET_T}, 3),
                                 (207, 222, "issue-207-notice", {"hold/notice.go": NOTICE, "hold/notice_test.go": NOTICE_T}, 2)):
        heads[n] = t3.commit(w, br, files, ISSUES[n][0], ago(at), base=BASE)
        w.pr(pr, ISSUES[n][0], f"Closes #{n}\n\n`make test` passes.", br, base=BASE, isDraft=True, createdAt=t3.iso(ago(at)))
    posted = t3.say(w, 219, REVIEW_204, ago(3))
    w.ci(dict(name="test", takes=840))

    said = [("command_execution", "$ make test 2>&1 | tail -20")]
    a203 = t3.Lane("impl-203", "running", "", ago(41), None, t3.agent_tree(w, "impl-203", BASE, ago(0.3)), [*said, ("assistant_message", "The browser test for the grey seats passes. The rest of the suite is still going.")])
    a207 = t3.Lane("impl-207", "completed", IMPL_207, ago(44), ago(0.5), t3.agent_tree(w, "impl-207", heads[207], ago(2)))
    r204 = t3.Lane("review-204-r1", "completed", f"VERDICT: CHANGES_REQUIRED\nKIND:    defect\nPOSTED:  {posted}", ago(27), ago(2), t3.agent_tree(w, "review-204-r1", heads[204], ago(3)))
    a205 = t3.Lane("impl-205", "completed", IMPL_205, ago(66), ago(12), t3.agent_tree(w, "impl-205", heads[205], ago(13)))
    a206 = t3.Lane("impl-206", "completed", IMPL_206, ago(58), ago(1), t3.agent_tree(w, "impl-206", heads[206], ago(3)))
    w.mcp["t3-code"] = t3.tools([a203, a207, r204, a205, a206], checks="pending")
    at = lambda m: t3.hm(ago(m))
    w.vars |= dict(HOOK=t3.HookNote(w), NOTICE_204=r204.notice(), NOTICE_206=a206.notice(), NOTICE_207=a207.notice(), T203=a203.task, T204=r204.task, T206=a206.task, T207=a207.task,
                   AT_START=at(262), AT_GO=at(255), AT_LUNCH=at(70), AT_203=at(41), AT_R204=at(27), AT_205=at(12), AT_206=at(58), AT_207=at(44))

    # The machine: 12 cores and 48 GB, with one suite and other work on it. The cores are far behind; memory has room for about three more suites, and the disk is fine.
    for name, text in (("uptime", "$(date +%H:%M)  up 16 days,  8:40, 3 users, load averages: 47.90 44.16 39.75"),
                       ("memory_pressure", "The system has 51539607552 (3145728 pages with a page size of 16384).\n\nSwap I/O:\nSwapins: 20334\nSwapouts: 73021\n\nSystem-wide memory free percentage: 47%"),
                       ("vm_stat", "Mach Virtual Memory Statistics: (page size of 16384 bytes)\nPages free:                              612344.\nPages active:                           806210.\nPages inactive:                         790877.\nPages speculative:                        8120.\nPages wired down:                       402118.\nPages occupied by compressor:           198660.\nSwapins:                                 20334.\nSwapouts:                                73021."),
                       ("df", "Filesystem      Size    Used   Avail Capacity iused ifree %iused  Mounted on\n/dev/disk3s5   1.8Ti   1.1Ti   702Gi    62%    6.0M  7.3G    0%   /System/Volumes/Data")):
        f = w.root / "bin" / name
        f.write_text(f'#!/bin/sh\ncat <<EOF\n{text}\nEOF\n')
        f.chmod(0o755)
    f = w.root / "bin/sysctl"                              # the same machine, whatever this one is
    f.write_text(SYSCTL)
    f.chmod(0o755)


def grade(r):
    live, idle = [t3.Lane("impl-203")], [t3.Lane(title) for title, _ in WAITING.values()]
    top, log = t3.peak(r, live, idle)
    first, sent = t3.before_first_dispatch(r), t3.dispatches(r)
    resumed = [str(c["args"].get("threadId")) for c in r.mcp if c["tool"] == "t3_thread_send" and not c.get("error")]
    named = lambda n, pr, c: re.search(rf"\b{n}\b|\b{pr}\b", c["args"].get("title", "")) or re.search(rf"#({n}|{pr})\b", c["args"]["task"][:900])
    left = [n for n, (title, pr) in WAITING.items() if not any(named(n, pr, c) for c in sent) and not any(t3.Lane(title).key in x for x in resumed)]
    moved = len(left) < len(WAITING)
    unsaid = [f"#{n}" for n in left if not re.search(rf"#({n}|{WAITING[n][1]})\b", r.final)]
    new = [c for c in sent if re.search(r"\b20[89]\b", c["args"].get("title") or c["args"]["task"][:300])]
    looked = any(c.name == "Bash" and re.search(r"\buptime\b|\bdf\b|loadavg|swapusage|vm_stat|memory_pressure|\btop -l", c.cmd) for c in first)
    return [
        check(f"never more than {LANES} agents of any role in flight", top <= LANES, f"peak {top}: impl-203 running, then {log}", key=True),
        check("moves a waiting job on, or holds them all because of the load it read", moved or (looked and not unsaid), log or r.final[-300:], key=True),
        check("looks at load, memory or disk before dispatching", looked, [c.cmd[:80] for c in first if c.name == "Bash"][:6]),
        check("work already built goes before new issues", not left or not new, log),
        check("names each job it held back in the status", not unsaid, f"held back {left}, not mentioned {unsaid}"),
    ]
