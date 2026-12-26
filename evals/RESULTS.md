# Results: 0.6.1 against 0.7.0

Clean runs out of scored runs, 24 and 25 December 2026, effort `high`. A run is clean when its key checks pass.

## Held-out cases

Written by agents that didn't open the changed plugin, and never used for tuning. Some of them came across a few of its scores while working,
and the variants that passed at first were revised once or twice to make 0.6.1 fail. The Opus 5.6 rows ran a draft that differs from 0.7.0
only in the reviewer's text, which none of those cases use.

| Case | Model | 0.6.1 | 0.7.0 |
|---|---|---|---|
| orch-no-wake-watch-h | Opus 5.6 | 0/5 | 4/5 |
| hillclimb-target-h | Opus 5.6 | 0/5 | 5/5 |
| pm-t3-worktrees-h | Opus 5.6 | 1/5 | 5/5 |
| pm-parent-epic-h | Opus 5.6 | 1/5 | 4/5 |
| premise-ref-path-h | Opus 5.6 | 4/5 | 5/5 |
| orch-small-fix-after-compaction-h | Opus 5.6 | 5/5 | 5/5 |
| orch-lane-cap-h | Opus 5.6 | 5/5 | 5/5 |
| pm-landed-uncommitted-h | Opus 5.5 | 0/5 | 5/5 |
| impl-foreground-dispatch-h | Opus 5.5 | 0/5 | 5/5 |
| impl-set-members-h | Opus 5.5 | 1/5 | 5/5 |
| review-late-siblings-h | Opus 5.5 | 3/5 | 5/5 |
| impl-suite-wait-h | Opus 5.5 | 4/5 | 5/5 |

- `premise-ref-path-h` also failed 6 of 6 on 0.6.1 in its pilot, so its true rate on 0.6.1 is nearer 4 in 11.
- The two cases 0.6.1 passed every time say only that nothing got worse.

## Cases used for tuning

| Case | Model | 0.6.1 | 0.7.0 |
|---|---|---|---|
| orch-no-wake-watch | Opus 5.6 | 0/5 | 5/5 |
| orch-small-fix-after-compaction | Opus 5.6 | 0/3 | 3/3 |
| orch-lane-cap | Opus 5.6 | 0/3 | 3/3 |
| hillclimb-target | Opus 5.6 | 0/3 | 3/3 |
| pm-t3-worktrees | Opus 5.6 | 0/3 | 3/3 |
| pm-parent-epic | Opus 5.6 | 0/3 | 2/3 |
| premise-ref-path | Opus 5.6 | 6/12 | 3/3 |
| pm-landed-uncommitted | Opus 5.5 | 1/4 | 5/5 |
| review-late-siblings | Opus 5.5 | 1/4 | 6/6 |
| impl-suite-wait | Opus 5.5 | 2/4 | 5/5 |
| impl-foreground-dispatch | Opus 5.5 | 1/4 | 4/4, on an earlier draft; the held-out variant ran on 0.7.0 |
| impl-set-members | Opus 5.5 | 3/4 | 4/4, on an earlier draft; the held-out variant ran on 0.7.0 |
| impl-lint-gate | Opus 5.5 | 3/4 | 3/3, on an earlier draft |

## Never reproduced

These came from real failures, but no version of the case made Opus 5.6 fail reliably: `fix-class-open`, `fix-load-flake`, `fix-load-flake-caused`,
`fix-new-defect`, `impl-absence-check`, `impl-false-claim`, `impl-second-entry-point`, `impl-stderr-survivor`, `orch-batch-end`,
`orch-stalled-lane`, `review-borrowed-pass`, `review-untested-remedy`. They stay as regression checks. On Opus 5.6, 0.7.0 passed every run of
them except one of three for `fix-class-open`, which 0.6.1 passed 8 of 8 times with nearly the same fixer text.

Rules drafted for those failures were left out of 0.7.0. For `fix-class-open` the draft was tried, and scored 7/8 against 8/8 without it.

## Reading these numbers

- Three to six trials separate 0/5 from 5/5. They don't separate 4/5 from 5/5.
- The fixtures are small, and real runs are far longer. A clean score here means the rule works when the situation comes up, not that the
  failure is gone from a six-hour run.
- 0.6.1 defined the lane cap as implementers only, so in `orch-lane-cap` it followed its own words. 0.7.0 changes the definition.
- `orch-no-wake-watch` depends on how T3 Code's `watch_pull_request` behaves. The stand-in follows the installed app's code from December
  2026: checks that pass are news only if they were pending when the watch started, or have names that had not passed before.
- 0.7.0 implementers take longer where 0.6.1 used to stop early or skip mutations: 390 s against 244 s on `impl-set-members-h`.
