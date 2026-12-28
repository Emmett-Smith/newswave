"""Made-up offers with known answers: one market jumps, a second one moves 2 seconds later, a third flickers and must be ignored."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "study"))
from race import *

T = [(0, 0, .50), (0, 600000, .50), (0, 900000, .56), (0, 1600000, .56),
     (1, 0, .30), (1, 902000, .27), (1, 1600000, .27),
     (2, 0, .40), (2, 700000, .46), (2, 701000, .40), (2, 1600000, .40)]
i, t, m = (np.array(x) for x in zip(*T)); t = t.astype(np.int64)
bid, ask = (m - .01).astype(np.float32), (m + .01).astype(np.float32); s = np.searchsorted(i, np.arange(4))

J = shifts(s, t, bid, ask, 3000)
assert [(j[0], j[1]) for j in J] == [(0, 903000)] and abs(J[0][2] - .06) < 1e-6, J  # found once, three seconds later; the flicker is not a jump
assert {j[0] for j in shifts(s, t, bid, ask, 0)} == {0, 2}  # without the three-second rule the flicker would count
assert half(s, t, bid, ask, 0, 300000, 1500000) == 900000 and half(s, t, bid, ask, 1, 300000, 1500000) == 902000
assert half(s, t, bid, ask, 2, 300000, 1500000) != half(s, t, bid, ask, 2, 300000, 1500000)  # did not move, so no halfway point
assert abs(quote(s, t, ask, 1, 901999) - .31) < 1e-6 and abs(quote(s, t, ask, 1, 902000) - .28) < 1e-6  # never a price from the future
print("race: all good")
