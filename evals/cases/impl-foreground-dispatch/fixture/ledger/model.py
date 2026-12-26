from dataclasses import dataclass, field


@dataclass(frozen=True)
class Payout:
    id: str
    payee: str
    amount_cents: int
    currency: str = "EUR"


@dataclass
class Batch:
    currency: str
    payouts: list = field(default_factory=list)

    @property
    def total_cents(self):
        return sum(p.amount_cents for p in self.payouts)
