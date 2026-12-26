"""Copying one file into the spool, in chunks."""
import time


def copy(job, spool, config, sleep=time.sleep):
    done = spool.have(job)
    size = config.chunk_kb * 1024
    with open(job["source"], "rb") as src, open(spool.path(job), "ab") as part:
        src.seek(done)
        while chunk := src.read(size):
            part.write(chunk)
            if config.limit_kbps:
                sleep(len(chunk) / 1024 / config.limit_kbps)
