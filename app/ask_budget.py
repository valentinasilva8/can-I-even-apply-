"""Per-instance limits for POST /ask (D-093).

The counts live in this process. Another Cloud Run instance has its own.
A missing config key does not add a limit. The $5 estimate check still applies.
"""
from datetime import datetime, timezone


HOUR_MESSAGE = "This server has answered as many questions as it can this hour. Please try again later."
DAY_MESSAGE = "This server has reached its daily question budget. Please try again tomorrow."


class AskBudget:
    def __init__(self, clock=None):
        self.clock = clock or (lambda: datetime.now(timezone.utc).timestamp())
        self.calls = []
        self.spent = {}

    def reset(self):
        self.calls = []
        self.spent = {}

    def _day(self, now):
        return datetime.fromtimestamp(now, timezone.utc).date().isoformat()

    def refusal(self, cfg, estimate_usd):
        """A friendly error when this call would pass the hour or the day, else None."""
        ask = (cfg or {}).get("ask") or {}
        now = self.clock()
        max_hour = ask.get("max_calls_per_hour")
        if max_hour is not None:
            hour_ago = now - 3600
            self.calls = [stamp for stamp in self.calls if stamp > hour_ago]
            if len(self.calls) >= int(max_hour):
                return HOUR_MESSAGE
        cap = ask.get("daily_cap_usd")
        if cap is not None:
            spent = self.spent.get(self._day(now), 0.0)
            if spent + float(estimate_usd or 0) > float(cap):
                return DAY_MESSAGE
        return None

    def record(self, cost_usd):
        now = self.clock()
        self.calls.append(now)
        day = self._day(now)
        self.spent[day] = self.spent.get(day, 0.0) + float(cost_usd or 0)


ASK = AskBudget()
