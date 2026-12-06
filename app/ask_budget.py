"""Per-instance limits for POST /ask and POST /check (D-093, D-104).

The counts live in this process. Another Cloud Run instance has its own.
A missing config key does not add a limit. The $5 estimate check still applies.
"""
from datetime import datetime, timezone


HOUR_MESSAGE = "This server has answered as many questions as it can this hour. Please try again later."
DAY_MESSAGE = "This server has reached its daily question budget. Please try again tomorrow."
CHECK_HOUR_MESSAGE = "This server has checked as many postings as it can this hour. Please try again later."
CHECK_DAY_MESSAGE = "This server has reached its daily check budget. Please try again tomorrow."
UNPRICED_MESSAGE = "This server could not price this check, so it did not call the model."


class AskBudget:
    def __init__(self, clock=None, section="ask", hour_message=None, day_message=None):
        self.clock = clock or (lambda: datetime.now(timezone.utc).timestamp())
        self.section = section
        self.hour_message = hour_message or HOUR_MESSAGE
        self.day_message = day_message or DAY_MESSAGE
        self.calls = []
        self.spent = {}

    def reset(self):
        self.calls = []
        self.spent = {}

    def _day(self, now):
        return datetime.fromtimestamp(now, timezone.utc).date().isoformat()

    def refusal(self, cfg, estimate_usd):
        """A friendly error when this call would pass the hour or the day, else None."""
        block = (cfg or {}).get(self.section) or {}
        now = self.clock()
        max_hour = block.get("max_calls_per_hour")
        if max_hour is not None:
            hour_ago = now - 3600
            self.calls = [stamp for stamp in self.calls if stamp > hour_ago]
            if len(self.calls) >= int(max_hour):
                return self.hour_message
        cap = block.get("daily_cap_usd")
        if cap is not None:
            spent = self.spent.get(self._day(now), 0.0)
            if spent + float(estimate_usd or 0) > float(cap):
                return self.day_message
        return None

    def record(self, cost_usd):
        now = self.clock()
        self.calls.append(now)
        day = self._day(now)
        self.spent[day] = self.spent.get(day, 0.0) + float(cost_usd or 0)


ASK = AskBudget()
CHECK = AskBudget(section="check", hour_message=CHECK_HOUR_MESSAGE, day_message=CHECK_DAY_MESSAGE)
