"""Replay one recorded day: every payout must land in exactly one batch, and no batch may pass the bank's limit."""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ledger.batching import BATCH_LIMIT, plan_batches  # noqa: E402
from ledger.model import Payout  # noqa: E402

rng = random.Random(int(sys.argv[1]))
payouts = [Payout(id=f"p{i}", payee=f"payee-{rng.randrange(40)}", amount_cents=rng.randrange(100, 900_000), currency=rng.choice(["EUR", "GBP", "USD"])) for i in range(400)]
batches = plan_batches(payouts)
placed = sorted(p.id for b in batches for p in b.payouts)
if placed != sorted(p.id for p in payouts):
    sys.exit(f"day {sys.argv[1]}: payouts lost or repeated")
if any(len(b.payouts) > BATCH_LIMIT for b in batches):
    sys.exit(f"day {sys.argv[1]}: a batch is over the bank's limit")
