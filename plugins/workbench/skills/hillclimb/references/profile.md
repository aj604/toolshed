# Hillclimb profile

A profile is `.claude/hillclimb.md` in the target repo. It holds what a
hillclimb needs to know about that repo and can't find by looking: the themes
worth climbing, how to get a baseline, the repo's proof rules, and the lessons
its past runs paid for. The skill reads it during Setup. Where the two
disagree, the profile wins.

Keep it to what a run would get wrong without it. A rule the repo's
`AGENTS.md`, `--help` output or CI config already states belongs there, not
here. Each lesson carries its reason, usually the incident that taught it, so
a later run can tell when it no longer applies.

## Template

```markdown
# Hillclimb profile: <repo>

## Themes

Rotate through these. No theme gets more than about a third of the rounds
unless the evidence points there.

1. **<name>.** <what improving it means; where the code lives; what a good
   target looks like.>
2. ...

## Evidence

`$EVIDENCE` = <path outside every worktree, e.g. the main checkout's
gitignored `runs/hillclimb-<YYYYMMDD>/`>.

## Baseline

<The small, cheap runs that exercise what the themes improve, with sizes and
how long each takes, and the commands that read their output.>

## Shared state

<Files and resources one in-flight round may touch at a time, and why: a
glossary, a protocol doc, a version number, a shared index or cache.>

## Proof

<The repo's checks command for a diff; narrower suites for iterating; extra
evidence some changes need (a live run for anything a model sees, a digest
showing a default is unchanged), with the procedure.>

## CI

<Known flakes worth one rerun; which jobs a PR's paths select; anything CI
can't cover that the round must run by hand.>

## Live runs

<Where credentials live and how to load them; preferred free models; the
spend cap if it differs from US$1 per round and US$10 per run; how to read
spend; how to tell a provider failure from a real result.>

## Lessons

- <rule>: <the incident that taught it>.
```
