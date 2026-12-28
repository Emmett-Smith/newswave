# Newswave

When news lands, one bet on Polymarket jumps, and the bets tied to it follow. This project watches that wave spread, second by second, and tests whether you can tell in advance which bets will follow and which way.

**[Open it](https://emmett-smith.github.io/newswave/web/)** (runs in your browser)

![The September 4 jobs report spreads from Fed bets to Bitcoin bets to Ethereum bets](screenshots/jobs.gif)

Each buoy is one market. A price rise lifts it, a fall pulls it under. Here the August jobs report comes out at 8:30:00. Fed bets move after 9 seconds, Bitcoin bets after 27, and Ethereum bets after 36 to 45.

## What I found

The program learned links from prices alone and never read a question. I locked it, wrote down six predictions, and only then downloaded the last six and a half weeks (November 8 to December 23, 2026).

- **Tied markets do follow.** Of the ones that moved in the next ten minutes, 67.6% went the way the program said (95% range 61.6% to 73.7%). Random markets on the same topic did not follow at all.
- **News takes about two minutes to cross.** When a jump becomes visible, the others have already made 66% of the move they will have made an hour later. After two minutes it is 87%.
- **You can't race it by hand.** Buying the followers at the next price somebody really paid made 0.9¢ per $1 contract at 6 seconds (−1.3 to 3.6) and lost 0.4¢ at two minutes (−1.9 to 1.2). Neither is a clear profit, and fees are not included.

![How far tied markets have moved, from a minute before the jump to an hour after](screenshots/wave.jpg)

![How often followers went the right way](screenshots/right.jpg)

## What I said would happen

| Prediction ([RULES.md](RULES.md), pushed before the download) | Result | |
| --- | --- | --- |
| Tied markets go the right way at least 65% of the time | 67.6% | Held |
| Also at least 65% when the two bets are about different events | 64.2% (53.5 to 77.6) | **Failed** |
| Random markets on the same topic stay within 0.3¢ of zero | 0.03¢ | Held |
| 45% to 70% of the one-hour move is made at the jump, 75% to 95% after two minutes | 66% and 87% | Held* |
| A price forecast beats "nothing changes" by 1% to 6% | 1.3% | Held |
| No clear profit two minutes late; between −1¢ and +3¢ at 6 seconds | −0.4¢, +0.9¢ | Held |

\* `final.py` prints this share against the ten-minute move by mistake. Measured that way it is 70.4% and 93%, and the first number just misses.

**One quirk I found after scoring.** A test showed that my jump finder skips a market for five minutes when a jump starts with very small trades. The rules don't say that. The table above is the score as it was run. Without the skip there are twice as many followers (2,994), and the right-way score is 68.9% (65.1% to 73.0%). Four other changes to the cut-offs gave 68% to 71%. See `study/after.json`.

![Election night at 8:40 PM: House and Senate bets rise and sink](screenshots/election.jpg)

## How it works

1. **Get every trade.** Polymarket trades settle on a public blockchain. `study/pull.py` streams them from [a public dataset](https://huggingface.co/datasets/SII-WANGZJ/Polymarket_data) without storing the full 50 GB file. Single games and short price bets are left out, which leaves about 10,600 markets.
2. **Find jumps.** A price moves 4¢ or more within two minutes, on at least $300.
3. **Learn links.** Every pair of markets is compared in five-minute steps. A link needs at least three shared days. The day with the biggest shared move is thrown out, so one coincidence can't make a link. That step removed most of the nonsense, such as a mayor's race in Bratislava "following" a Spider-Man film.
4. **Relearn every two weeks**, using only the past, and follow each jump's linked markets for an hour.
5. **Draw it.** Linked markets pull together like springs, which makes the map. Buoy heights are real prices. The rings are drawn for the eye, and their speed means nothing.

## What it leaves out

- Prices come from trades, not standing offers. In quiet markets the last price can be old.
- Block times are rounded to about two seconds.
- About 60% of tied markets did not trade at a new price within ten minutes. They are not counted in the right-way score.
- Moving together is not cause. Usually both markets heard the same news.
- Markets were picked by total trading over their whole life, which is only known afterwards. That affects which markets are included, not which way they move.
- The map on the page uses all the weeks. The test did not.

## Run it

```bash
python3 -m http.server          # then open localhost:8000/web/
```

The study needs Python 3.12 with `duckdb`, `numpy` and `numba`. The whole download takes about a minute and a half.

```bash
pip install duckdb numpy numba
python tests/test_links.py      # a made-up market with known answers, no download
python study/pull.py markets
python study/pull.py trades 2026-08 2026-09 2026-10 2026-11a 2026-11b 2026-12
python study/final.py build     # the weeks it was built on
python study/after.py           # the held-out weeks again, with other cut-offs
python study/map.py && python study/export.py   # files for the page
```

`study/final.py score` refuses to run twice; its results are in `study/final.json`.

Built with AI assistance. Trades: Wang and Li, [Polymarket Data](https://github.com/SII-WANGZJ/Polymarket_data), MIT license. [three.js](https://threejs.org) draws the sea. Font: Familjen Grotesk, SIL Open Font License. Not affiliated with Polymarket. Not trading advice.
