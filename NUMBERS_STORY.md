# Where did the numbers come from? — Koshary Rocket DSS

**One paragraph to say in the presentation:**

> These are planning estimates, not real sales data. No real sales data was
> available, and the brief allows numbers from a course-style problem.
> We started from footfall, not from profit. Net payoff = Customers ×
> Average bill × Gross margin (40%) − Fixed cost − Waste. For a Win night
> at the Stadium we assumed 2,400 customers — about 3% of a 75,000-capacity
> stadium crowd — × 120 EGP × 40% − 25,000 EGP fixed cost, which is about
> 90,000 EGP (90.2k before rounding). Every input can be changed live in
> the app, and the method stays the same.

## The correction — there is no single uniform rule

An earlier version of this file said "a Draw is about 60% of the Win
crowd, a Loss about 13–20%". That rule does **not** reproduce the payoff
table, and it has been removed. The four locations behave differently,
and that difference is the point of the problem:

- **Fan zones (Stadium, Downtown) collapse when Egypt does not win:**
  Draw is 56% / 44% of the Win crowd, Lose is 20% / 15%.
- **Maadi regulars stay:** Draw 89%, Lose 78% of the Win crowd.
- **Delivery is counter-cyclical:** Draw 89%, Lose **133%** of the Win
  orders — when Egypt loses, people stay home and order in.

## The full 12-cell reconciliation

Customers are the implied demand that, with the stated Waste, reproduces
every payoff in the table exactly (within rounding). Waste is zero for
Win and Draw. For a Lose night at the two big locations, Waste is the
prepared food written off: they stocked for a Win-night crowd, most of
it went unsold. Downtown stocked the most, so its Waste (57k) is the
largest.

| Alternative | State | Customers / orders | % of Win | Avg bill | Gross profit 40% | Fixed cost | Waste | Net payoff |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Park near Cairo Stadium | Win | 2,400 | 100% | 120 | 115.2k | 25k | 0 | **90k** |
| Park near Cairo Stadium | Draw | 1,354 | 56% | 120 | 65.0k | 25k | 0 | **40k** |
| Park near Cairo Stadium | Lose | 480 | 20% | 120 | 23.0k | 25k | 28k | **−30k** |
| Downtown Fan Zone (Tahrir) | Win | 3,750 | 100% | 120 | 180.0k | 30k | 0 | **150k** |
| Downtown Fan Zone (Tahrir) | Draw | 1,667 | 44% | 120 | 80.0k | 30k | 0 | **50k** |
| Downtown Fan Zone (Tahrir) | Lose | 563 | 15% | 120 | 27.0k | 30k | 57k | **−60k** |
| Regular spot in Maadi | Win | 1,125 | 100% | 100 | 45.0k | 10k | 0 | **35k** |
| Regular spot in Maadi | Draw | 1,000 | 89% | 100 | 40.0k | 10k | 0 | **30k** |
| Regular spot in Maadi | Lose | 875 | 78% | 100 | 35.0k | 10k | 0 | **25k** |
| Delivery apps only | Win | 750 | 100% | 150 | 45.0k | 5k | 0 | **40k** |
| Delivery apps only | Draw | 667 | 89% | 150 | 40.0k | 5k | 0 | **35k** |
| Delivery apps only | Lose | 1,000 | 133% | 150 | 60.0k | 5k | 0 | **55k** |

Check one cell by hand, Downtown — Draw:
1,667 × 120 × 40% = 80.0k gross − 30k fixed − 0 waste = **50k**. ✓

Check one Lose cell, Stadium — Lose:
480 × 120 × 40% = 23.0k gross − 25k fixed − 28k waste = **−30k**. ✓

Notes:
- The only outside anchor is the stadium capacity (75,000, public
  knowledge). The 3% pass-by rate, the bills, the crowd percentages and
  the Waste figures are **assumptions**, stated as such — that is the
  difference between "numbers from our heads" and "an estimate with a
  method".
- If the doctor disagrees with 2,400 customers, or with 57k of Waste at
  Downtown on a Lose night, change the number in the app — the method
  stays the same and the recommendation updates.
