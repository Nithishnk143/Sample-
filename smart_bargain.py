# smart_bargain.py
import re
from dataclasses import dataclass

CURRENCY_RE = r"(?:₹|Rs\.?|INR|\$|€|£)"

def extract_amount(text: str) -> int | None:
    # Look for last numeric "Offer" line first
    offer_line = re.findall(rf"Offer:\s*({CURRENCY_RE})?\s*([0-9]+)", text, flags=re.I)
    if offer_line:
        _, num = offer_line[-1]
        return int(num)
    # fallback: any currency/number
    m = re.findall(rf"({CURRENCY_RE})\s*([0-9]+)", text, flags=re.I)
    if m:
        _, num = m[-1]
        return int(num)
    m2 = re.findall(r"\b([0-9]{2,})\b", text)
    return int(m2[-1]) if m2 else None

@dataclass
class AgentState:
    role: str                 # "buyer" or "seller"
    min_price: int | None
    max_budget: int | None
    last_offer: int
    concession_rate: float    # 0..1
    currency: str

    def next_rule_offer(self, other_last: int) -> int:
        # Rule-based nudge toward midpoint
        if self.role == "buyer":
            target = max(other_last, 0)
            step = int((self.max_budget - self.last_offer) * self.concession_rate)
            nxt = min(self.last_offer + max(step, 1), self.max_budget)
            return min(nxt, max(target - 1, 0)) if other_last and other_last < self.max_budget else nxt
        else:
            # seller
            step = int((self.last_offer - self.min_price) * self.concession_rate)
            nxt = max(self.last_offer - max(step, 1), self.min_price)
            return max(nxt, other_last + 1) if other_last and other_last > self.min_price else nxt
