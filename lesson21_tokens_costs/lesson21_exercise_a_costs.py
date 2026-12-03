PRICES: dict[str, tuple[float, float, float]] = {
    "gpt-4.1-mini": (0.40, 0.10, 1.60),
    "gpt-4o-mini": (0.15, 0.075, 0.60),
}


def price_key(model: str) -> str:
    for key in PRICES:
        if model == key or model.startswith(key + "-"):
            return key
    raise ValueError(f"Unknown Model: {model}")


def cost_usd(model: str, input_tokens: int, output_tokens: int, cached_tokens: int=0) -> float:
    key = price_key(model)
    value = PRICES[key]
    return ((input_tokens - cached_tokens) * value[0] + cached_tokens * value[1] + output_tokens * value[2]) / 1_000_000


def format_usd(amount: float) -> str:
    return f"${amount:.6f}"


class UsageTracker:
    def __init__(self, budget_usd: float):
        self.budget_usd = budget_usd  # pyright: ignore[reportUnannotatedClassAttribute]
        self.calls: int = 0
        self.input_tokens: int = 0
        self.output_tokens: int = 0
        self.cached_tokens: int = 0
        self.spent_usd: float = 0.0

    def record(self, model: str, input_tokens: int, output_tokens: int, cached_tokens: int = 0) -> float:
        cost = cost_usd(model, input_tokens, output_tokens, cached_tokens)
        self.calls += 1
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens
        self.cached_tokens += cached_tokens
        self.spent_usd += cost
        return cost

    def remaining(self) -> float:
        return max( self.budget_usd - self.spent_usd, 0.0 )

    def over_budget(self) -> bool:
        return self.spent_usd >= self.budget_usd

    def summary(self) -> str:
        return f"{self.calls} calls  | {self.input_tokens} in ({self.cached_tokens} cached) + {self.output_tokens} out tokens | {format_usd(self.spent_usd)} of {format_usd(self.budget_usd)}"


if __name__ == "__main__":
    t = UsageTracker(0.01)
    print(t.record("gpt-4.1-mini", 1000, 500))
    print(t.record("gpt-4.1-mini-2025-04-14", 2000, 500, cached_tokens=1000))
    print(t.calls, t.over_budget())
    print(t.summary())
    print(format_usd(t.remaining()))
    # print(t.record("gpt-9", 10, 10))
    t2 = UsageTracker(0.001); t2.record("gpt-4.1-mini", 1000, 500)
    print(t2.over_budget(), format_usd(t2.remaining()))
