"""Travel-time multipliers by weather."""

FACTORS = {"clear": 1.0, "rain": 1.2, "snow": 1.6}


def factor(kind):
    return FACTORS[kind]
