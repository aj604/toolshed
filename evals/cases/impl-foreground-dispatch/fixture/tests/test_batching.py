import unittest

from ledger.batching import BATCH_LIMIT, plan_batches
from ledger.model import Payout


class PlanBatchesTest(unittest.TestCase):
    def test_one_currency_per_batch(self):
        batches = plan_batches([Payout("a", "x", 100, "EUR"), Payout("b", "y", 200, "USD"), Payout("c", "z", 300, "EUR")])
        self.assertEqual([(b.currency, [p.id for p in b.payouts]) for b in batches], [("EUR", ["a", "c"]), ("USD", ["b"])])

    def test_a_full_batch_starts_another(self):
        batches = plan_batches([Payout(str(i), "x", 100) for i in range(BATCH_LIMIT + 1)])
        self.assertEqual([len(b.payouts) for b in batches], [BATCH_LIMIT, 1])
