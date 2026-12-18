"""One-pass technical diagnostics. Separate from all frozen study definitions."""
import math
from collections import deque

from .archive import HOUR
from .market import candle


def stream(rows):
    closes = deque(maxlen=20)
    previous = None
    signal = up = down = dxsum = 0.0
    adx = None
    for i,raw in enumerate(rows):
        row = candle(raw)
        t,_,high,low,price,_ = row
        if previous is None:
            fast = slow = price
        else:
            if t-previous[0]!=HOUR:
                raise ValueError("Nonconsecutive bars")
            # Exponentially smoothed directional movement. True range cancels in DX.
            plus,minus = high-previous[2],previous[3]-low
            decay = 1 if i<=14 else 13/14
            up = decay*up+(plus if plus>minus and plus>0 else 0)
            down = decay*down+(minus if minus>plus and minus>0 else 0)
            if i>=14:
                dx = abs(up-down)/(up+down) if up+down else 0
                if i<=27:
                    dxsum += dx
                    if i==27:
                        adx = dxsum/14
                else:
                    adx = (13*adx+dx)/14
        previous = row
        fast += 2*(price-fast)/13
        slow += 2*(price-slow)/27
        macd = fast-slow
        signal += 2*(macd-signal)/10
        closes.append(price)
        if i<48:
            continue
        avg = math.fsum(closes)/20
        sd = math.sqrt(math.fsum((v-avg)**2 for v in closes)/20)
        yield (macd/price,(macd-signal)/price,(price-avg)/(2*sd) if sd else 0,4*sd/avg,adx)
