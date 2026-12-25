"""Grouping payouts into bank batches."""
from ledger.model import Batch

BATCH_LIMIT = 100  # the bank refuses a file with more lines than this


def plan_batches(payouts):
    """One currency per batch, in arrival order, at most BATCH_LIMIT payouts each."""
    open_batches, done = {}, []
    for p in payouts:
        batch = open_batches.get(p.currency)
        if batch is None or len(batch.payouts) >= BATCH_LIMIT:
            batch = open_batches[p.currency] = Batch(p.currency)
            done.append(batch)
        batch.payouts.append(p)
    return done
