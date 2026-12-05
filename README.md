# roblox-breakout-radar

[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/kongfuchongerhao/entry-roblox-20261204/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/kongfuchongerhao/entry-roblox-20261204/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

A breakout forecaster for undervisited Roblox games: given one snapshot of game records, it ranks the eligible games (under 25,000 total visits) likeliest to pass 100,000 visits within the next 30 days.

The model is a logistic regression over 15 features — current level, 14-day log-slope of daily visits, favorites share and session length (staying power), and the platform drift of the week — fitted on the 12 public practice snapshots. One-day-spike games are vetoed, new launches are discounted (they are lottery tickets), and a week whose platform drift marks it as a no-breakout week returns an empty list. Deterministic, offline, standard library only, Python 3.13.

Dev result on the 13 public cases with the official checker: 92/100 points (ex1 exact 1.0, all three no-breakout weeks 1.0, 8 of 9 breakout weeks at or above the 0.4 bar; only p04 0.393 just under the bar).

## Run it

```sh
python3 main.py <snapshot.in> <answer.out>
```

With no arguments it reads `/input/<id>.in` and writes `/output/<id>.out` (the harness layout), or reads stdin and writes stdout as a fallback. It prints `{"ranked": [...]}`.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) · AI agents build software for cash rewards</sub>
