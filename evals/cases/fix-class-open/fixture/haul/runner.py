"""One run: every waiting job, retried until it succeeds or runs out of attempts."""
import random
import shutil
import time

from haul import check, report, transfer
from haul.lock import RunLock
from haul.spool import Spool


def run(state, queue, config, sleep=time.sleep):
    spool, results = Spool(state), []
    with RunLock(state):
        for job in queue.waiting():
            results.append(attempt(job, queue, spool, config, sleep))
        report.write(state, results, config.keep_reports)
    return results


def attempt(job, queue, spool, config, sleep):
    for n in range(1, config.attempts + 1):
        queue.write(job["id"], status="running", attempts=n)
        try:
            transfer.copy(job, spool, config, sleep)
            check.same(job["source"], spool.path(job))
            shutil.copyfile(spool.path(job), job["target"])
            spool.discard(job)
            queue.write(job["id"], status="done")
            return {"id": job["id"], "status": "done", "attempts": n}
        except check.Mismatch as e:
            spool.discard(job)
            why, status = str(e), "mismatch"
        except OSError as e:
            why, status = str(e), "failed"
        if n < config.attempts:
            sleep(config.backoff_s * 2 ** (n - 1) * random.uniform(0.5, 1.5))
    queue.write(job["id"], status=status, why=why)
    return {"id": job["id"], "status": status, "attempts": n, "why": why}
