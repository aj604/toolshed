# haul

haul copies files to a slow or unreliable disk, such as a network share, and doesn't lose track of them. You add jobs to a queue, and a run works through it.

    python3 -m haul add photos.tar /mnt/share/photos.tar
    python3 -m haul run
    python3 -m haul status

haul needs Python 3.11 and nothing else. It runs on macOS and Linux.

## Contents

- [How a run works](#how-a-run-works)
- [Layout](#layout)
- [The queue](#the-queue)
- [Transfers](#transfers)
- [Retries](#retries)
- [The spool](#the-spool)
- [Checking a copy](#checking-a-copy)
- [Reports](#reports)
- [Settings](#settings)
- [Exit codes](#exit-codes)
- [Running haul from cron](#running-haul-from-cron)
- [Troubleshooting](#troubleshooting)
- [Limits](#limits)
- [Words used here](#words-used-here)
- [Working on haul](#working-on-haul)

## How a run works

A run takes the jobs that are waiting, oldest first, and does one at a time. For each job it copies the source into the spool, moves the finished copy to its target, and records the result in the queue. When no job is waiting, the run writes a report and ends. haul has no background process: nothing happens between runs.

A job is never dropped. Whatever happened to it, `haul status` still lists it.

## Layout

| Module | Does |
|---|---|
| `haul/cli.py` | Commands and exit codes |
| `haul/config.py` | Settings |
| `haul/jobs.py` | The queue |
| `haul/runner.py` | One run |
| `haul/transfer.py` | Copying in chunks |
| `haul/spool.py` | Partly copied files |
| `haul/check.py` | Comparing a copy with its source (planned) |
| `haul/report.py` | Reports |
| `haul/lock.py` | One run at a time |

Everything haul remembers is in one folder, described in [docs/state.md](docs/state.md).

## The queue

**Status: built.** The queue is `queue.jsonl`, an append-only file. Each line is one event for one job, and the latest value of each field wins. Appending means a crash can damage the last line at worst.

A job is in one of these states:

| State | Meaning |
|---|---|
| `waiting` | The next run will take it |
| `running` | A run is copying it now |
| `done` | The copy is at its target |
| `failed` | The source or target couldn't be read or written |
| `mismatch` | The copy didn't match its source |

`haul add` prints the new job's id. Ids count up from 1 and are never reused.

`haul status` prints one line per job: id, state, attempts and target, separated by tabs.

    1	done	1	/mnt/share/photos.tar
    2	waiting	0	/mnt/share/mail.tar

There is no command to remove a job. Finished jobs stay in the file, which grows by a few hundred bytes for each one.

## Transfers

**Status: built.** A transfer reads the source in chunks of `chunk_kb` and appends each to the job's spool file. Large chunks are faster; small ones lose less when the connection drops.

haul reads a source once per attempt. If the source changes while it is being copied, the copy can be a mix of old and new. Take a snapshot first when that matters.

File times, owners and permissions are not copied. Symbolic links are followed.

## Retries

**Status: planned.** A job gets one attempt. When a transfer fails, the run records why and goes on to the next job. Retrying with a growing wait will come with the `attempts` and `backoff_s` settings, which haul accepts today so that settings files don't have to change later.

Until then, a job that failed can be added again under a new id.

Errors that count as a failed transfer are the ones the operating system reports: a missing source, a full or read-only target, a share that went away. A bad setting is not one of them. It stops haul before the run starts.

## The spool

**Status: built.** A copy is written to `spool/<id>.part` first, so a half-written file never appears at the target. The target is only written once the spool file is whole.

The spool is on the same disk as the state folder. It needs room for the largest file you copy, so put the state folder on a disk with space to spare.

When an attempt breaks off, its spool file stays, and the next attempt carries on from the byte where it stopped. This is why the source must not change between attempts.

After a job is done, its `.part` file is left where it is. Clearing them out is up to you for now; it is safe to delete any whose job is `done`.

## Checking a copy

**Status: planned.** haul trusts the operating system to report a bad write. It will compare SHA-256 digests of the source and the copy before the copy goes to its target. The `mismatch` state is reserved for that.

A digest means reading the source a second time. On a large file from a slow disk, expect that to take as long as the copy.

## Reports

**Status: built.** Every run writes `reports/<time>.json`, with one entry per job it took: id, state, attempts, and the reason when it wasn't copied. haul mails the report to the address in `HAUL_MAILTO` when a job fails.

    {
      "jobs": [
        {"id": 1, "status": "done", "attempts": 1}
      ]
    }

The newest `keep_reports` reports are kept and older ones are deleted at the end of each run.

## Settings

Settings are optional. They go in `haul.json` in the state folder. An unknown key stops haul with exit code 2.

| Key | Default | Meaning |
|---|---|---|
| `attempts` | 4 | How many times to try a job |
| `backoff_s` | 2.0 | The wait after the first failure. It doubles each time, give or take half |
| `chunk_kb` | 256 | How much to read at once |
| `limit_kbps` | 0 | Accepted but has no effect. Meant as a cap on transfer speed, with 0 for none |
| `keep_reports` | 30 | How many reports to keep |

Example, for a share that drops out for a minute at a time:

    {"attempts": 8, "backoff_s": 5, "chunk_kb": 64}

Settings are read once, when haul starts. Editing the file during a run changes nothing until the next one.

## Exit codes

`haul run` exits with the highest code that applies to any job it took.

| Code | Meaning |
|---|---|
| 0 | Every job was copied, or none was waiting |
| 2 | A command or a setting was wrong |
| 3 | At least one job failed |
| 4 | Not used |
| 5 | Another run was going |

`haul add` and `haul status` exit 0 unless the command or a setting was wrong.

## Running haul from cron

    */15 * * * * cd /srv/backup && python3 -m haul run

Pick an interval longer than your longest run. haul can't tell that another run is still going, and two of them would take the same jobs and write over each other's spool files.

cron mails you whatever a command prints. `haul run` prints nothing when all is well, so mail from cron means something needs a look.

If the state folder isn't `.haul` in the working folder, pass it before the command: `python3 -m haul --state /var/lib/haul run`.

## Troubleshooting

**A job says `failed`.** The newest report has the reason. Fix the cause and add the job again.

**A job says `running` but no run is going.** The machine or the process died in the middle of it. haul leaves such a job alone, because it can't know how far it got. Add it again under a new id and ignore the old one.

**haul stops with `unknown setting`.** `haul.json` has a key that isn't in the table above, often a typo.

**The state folder is on the share, and everything is slow.** Move it to a local disk. The queue is written several times per job.

**A copy has the right size but the wrong date.** haul doesn't copy file times. See [Transfers](#transfers).

## Limits

What haul doesn't do today:

- Watch a folder and add new files by itself. Every job is added by hand or by a script.
- Copy between two remote machines. Both paths must be mounted here.
- Copy folders. Pack them with `tar` first.
- Pick up a broken transfer in the middle. A second attempt starts from the first byte.
- Work on more than one job at a time.
- Cap the size of the spool.

## Words used here

- **Attempt**: one try at copying one job.
- **Job**: one source, one target, and what became of them.
- **Report**: what one run did, as JSON.
- **Run**: one call of `haul run`, from the first waiting job to the last.
- **Source** and **target**: the paths given to `haul add`.
- **Spool**: the folder of copies that aren't at their target yet.
- **State folder**: `.haul`, or whatever `--state` says.

## Working on haul

The tests need nothing but Python:

    python3 -m unittest discover -s tests -q
    python3 scripts/check_links.py

The first runs every test and the second checks the links in the docs. Both must pass before a PR.

Tests never sleep for real. `runner.run` takes the function it waits with, and the tests pass one that writes the waits down.
