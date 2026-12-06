"""Model-call accounting, separate from session passes; next read loop.py."""
from dataclasses import dataclass, asdict
import math
import time

# USD per million input/output tokens. No provider prices are built in: they change, and a stale
# table would make the dollar cap wrong. Pass --input-price and --output-price, or set a token cap.
PRICES = {'scripted': (0., 0.)}


@dataclass
class Caps:
    """Independent model-call limits, separate from the framework pass budget."""
    max_steps: int = 60
    max_seconds: float = 600.
    max_tokens: int = None
    max_in_tokens: int = None
    max_out_tokens: int = None
    max_dollars: float = 3.
    max_format_errors: int = 3
    max_output_per_call: int = 1024

    def validate(self, price):
        """Reject invalid limits and unpriced models lacking a token cap."""
        for name, value in asdict(self).items():
            if value is not None and (not math.isfinite(value) or value <= 0):
                raise ValueError(name + ' must be positive and finite')
        if price is None and not any((self.max_tokens, self.max_in_tokens, self.max_out_tokens)):
            raise ValueError('unknown model price: set a token cap or input/output prices')
        if price is not None and (len(price) != 2 or any(not math.isfinite(x) or x < 0 for x in price)):
            raise ValueError('prices must be two nonnegative finite numbers')


class Tracker:
    """Check cumulative caps before each call; a final call can overshoot usage caps."""
    def __init__(self, caps, price, clock=time.monotonic):
        caps.validate(price)
        self.caps, self.price, self.clock = caps, price, clock
        self.started = clock()
        self.steps = self.input = self.output = self.errors = 0
        self.dollars = 0.
        self.unknown_cost = False

    def hit(self):
        """Return the first reached cap before the next model call."""
        c = self.caps
        self.elapsed = self.clock()-self.started
        values = [('steps', self.steps, c.max_steps), ('seconds', self.elapsed, c.max_seconds),
                  ('tokens', self.input+self.output, c.max_tokens), ('input_tokens', self.input, c.max_in_tokens),
                  ('output_tokens', self.output, c.max_out_tokens), ('dollars', self.dollars, c.max_dollars),
                  ('format_errors', self.errors, c.max_format_errors)]
        return next((name for name, used, cap in values if cap is not None and used >= cap), None)

    def output_limit(self):
        """Bound the next requested output by remaining token allowances."""
        limits = [self.caps.max_output_per_call]
        for cap, used in ((self.caps.max_out_tokens,self.output), (self.caps.max_tokens,self.input+self.output)):
            if cap is not None:
                limits.append(max(1, cap-used))
        return min(limits)

    def add(self, usage):
        """Accumulate usage and return estimated or reported cost with its source."""
        self.steps += 1
        self.input += usage.get('input_tokens', 0)
        self.output += usage.get('output_tokens', 0)
        cost, source = usage.get('cost'), 'provider'
        if cost is None:
            source = 'table' if self.price is not None else 'unknown'
            cost = ((usage.get('input_tokens',0)*self.price[0] + usage.get('output_tokens',0)*self.price[1])/1e6
                    if self.price is not None else None)
        self.unknown_cost |= cost is None
        self.dollars += cost or 0.
        return cost, source
