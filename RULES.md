# Rules, written before the held-out weeks were downloaded

Written Dec 28 2026. The held-out weeks are November 8 to December 23, 2026. Their trades had not been downloaded when this was committed; `study/pull.py` refuses them until the file `LOCKED` exists. One thing about them was visible: the market list, taken on December 24, holds each market's total trading volume, and only markets above $20,000 were fetched. That decides which markets are included, not which way they move.

**A jump.** A market's price moves 4 cents or more within two minutes, on at least $300 of trading, after 30 quiet minutes. Single games and short price bets are left out. Five-minute stretches where six or more events from four or more topics all jump are treated as an exchange problem and dropped by rule.

**A link.** Learned from prices only, never from words. Two markets are linked if their five-minute moves went together on at least three days, with a correlation of 0.10 or more after throwing out the day with the biggest shared move. Links are relearned every two weeks from everything before.

**The test.** After each jump, up to 12 linked markets are followed for an hour. "Right way" asks whether a follower's price, from 6 seconds to 10 minutes after the jump, moves in the direction the link says, among those that move at all. Ranges come from resampling whole days.

**The forecast.** Three numbers in a straight line (`study/locked.json`), fitted on September to November 7, against the baseline that the price stays where it is.

**The trade.** Pay the next price a buyer really paid within ten minutes, get out at the next price a seller really got an hour later. No fees are charged, so this flatters it.

**What I expect** (build weeks in brackets):

1. Linked markets move the right way at least 65% of the time (76.1%), with the whole range above 50%.
2. For links between different events alone, also at least 65% (79.9%).
3. Random markets on the same topic do not follow: their average move at 10 minutes is within 0.3 cents of zero (0.0).
4. News takes about two minutes to cross. When the jump becomes visible, followers have made 45% to 70% of their one-hour move (57%), and after two minutes 75% to 95% (84%).
5. The forecast's error is 1% to 6% smaller than the baseline's (3.4% when each week was left out in turn, 3.3% as fitted).
6. It is not free money. Two minutes late, the trade has no clear profit: its range includes zero or lies below it (-0.4 cents, -1.5 to 0.9). At 6 seconds the average is between -1 and +3 cents (+0.9).

The held-out weeks are scored once by `python study/final.py score`, which refuses to run twice.
