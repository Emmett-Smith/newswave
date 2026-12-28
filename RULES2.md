# Second round: rules, written before the new days were opened

Written Dec 28 2026. The first round used trades. A trade shows a price only when somebody deals, so a quiet market can look slow when its offers have already changed. This round uses the offers themselves (the best buyer and seller, to the millisecond), recorded by [archive.pendulumflow.com](https://archive.pendulumflow.com) (CC BY-NC 4.0).

**Days.** I looked at December 21, 17:00 to December 23, 24:00 UTC. These are days the first round had already opened. The new days are:

- **Part A:** December 24, 00:00 to December 26, 15:00 UTC. Published when I wrote this, but not downloaded. `study/books.py` refuses them until the file `LOCKED2` exists.
- **Part B:** December 28, 00:00 to January 2, 24:00 UTC. Not published yet. Scored the same way later, with nothing changed.

**A jump.** The middle price is 4 cents from where it stood two minutes earlier and has stayed at least that far for three seconds. Buyer and seller are at most 6 cents apart. After a jump, a market is left alone for 30 minutes.

**Links.** Learned from trades before December 20 only, by the first round's rules. Up to 12 linked markets are followed, among those that already had offers. Both sides must be quoted, at most 10 cents apart, the whole time. Sports are left out this time, because the files are too big to fetch politely.

**The trade.** Two seconds after the jump, buy at the real asking price. Get out an hour later at the real bid. Polymarket's fees are charged both ways, by topic.

**Ranges** resample three-hour blocks, so one Bitcoin rally counts once. That matters: on the days I looked at, the trade made 1.0 cent on average, and nearly all of it was one rally on December 22.

**What I expect** (first look in brackets: 214 jumps, 62 of them with linked markets, 104 pairs):

1. Of linked markets that moved half a cent or more, from ten minutes before the jump to ten minutes after, at least 85% go the right way (96%).
2. Random markets on the same topic do not: their average move stays within 0.3 cents of zero (-0.05).
3. When the jump shows, linked markets have already made at least 65% of their move (76%).
4. Nobody leads. The linked market gets halfway before the one that jumped in 35% to 65% of cases (49%).
5. They get halfway within 5 seconds of each other in 30% to 60% of cases (42%).
6. It is not free money. The trade shows no clear profit: its range includes zero or lies below it (+1.0 cent, -2.8 to 4.5). With crypto left out it loses on average (-3.2 cents).

Each part is scored once by `python study/race.py score a` (or `b`), which refuses to run twice.
