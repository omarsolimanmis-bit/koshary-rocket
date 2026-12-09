from __future__ import annotations

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Technique 1: Decision Analysis
# ---------------------------------------------------------------------------
def decision_analysis(payoff: pd.DataFrame, priors: pd.Series) -> dict:
    """payoff: rows = alternatives, columns = states of nature."""
    P = payoff.astype(float)
    p = priors.reindex(P.columns).astype(float)

    maximax = P.max(axis=1)                      # best case of each alternative
    maximin = P.min(axis=1)                      # worst case of each alternative
    regret = P.rsub(P.max(axis=0), axis=1)       # best payoff in column - payoff
    max_regret = regret.max(axis=1)
    emv = P.mul(p, axis=1).sum(axis=1)

    summary = pd.DataFrame(
        {
            "Maximax": maximax,
            "Maximin": maximin,
            "Max Regret": max_regret,
            "EMV": emv,
        }
    )

    ev_perfect = float((P.max(axis=0) * p).sum())   # EV with Perfect Information
    evpi = ev_perfect - float(emv.max())

    return {
        "summary": summary,
        "regret": regret,
        "best": {
            "Maximax": maximax.idxmax(),
            "Maximin": maximin.idxmax(),
            "Minimax Regret": max_regret.idxmin(),
            "EMV": emv.idxmax(),
        },
        "ev_perfect": ev_perfect,
        "evpi": evpi,
    }


# ---------------------------------------------------------------------------
# Technique 2: Decision Tree (with a sampling-information branch)
# ---------------------------------------------------------------------------
def decision_tree(
    payoff: pd.DataFrame,
    priors: pd.Series,
    likelihood: pd.DataFrame,
    survey_cost: float,
) -> dict:
    """
    likelihood: rows = signals, columns = states, entry = P(signal | state).
    Each column must sum to 1.
    """
    P = payoff.astype(float)
    pri = priors.reindex(P.columns).astype(float)
    L = likelihood.reindex(columns=P.columns).astype(float)

    # --- Branch 1: no poll
    emv_prior = P.mul(pri, axis=1).sum(axis=1)
    best_no_survey = emv_prior.idxmax()
    ev_no_survey = float(emv_prior.max())

    # --- Branch 2: buy the poll
    joint = L.mul(pri, axis=1)                       # P(signal and state)
    p_signal = joint.sum(axis=1)                     # P(signal)
    posterior = joint.div(p_signal.replace(0, np.nan), axis=0).fillna(0.0)

    emv_after = {}
    best_after = {}
    for s in L.index:
        e = P.mul(posterior.loc[s], axis=1).sum(axis=1)
        emv_after[s] = e
        best_after[s] = e.idxmax()

    ev_survey_gross = float(sum(p_signal[s] * emv_after[s].max() for s in L.index))
    ev_survey_net = ev_survey_gross - float(survey_cost)
    evsi = ev_survey_gross - ev_no_survey

    buy = ev_survey_net > ev_no_survey
    return {
        "emv_prior": emv_prior,
        "best_no_survey": best_no_survey,
        "ev_no_survey": ev_no_survey,
        "p_signal": p_signal,
        "posterior": posterior,
        "emv_after": emv_after,
        "best_after": best_after,
        "ev_survey_gross": ev_survey_gross,
        "ev_survey_net": ev_survey_net,
        "evsi": evsi,
        "survey_cost": float(survey_cost),
        "buy_survey": bool(buy),
        "ev_optimal": max(ev_survey_net, ev_no_survey),
    }


# ---------------------------------------------------------------------------
# NEW: helpers added in the review — no formula above was changed.
# ---------------------------------------------------------------------------

def normalize_priors(priors: pd.Series) -> tuple[pd.Series, bool, float]:
    """Return (normalized priors, was_changed, original_sum).

    The app no longer stops when probabilities do not sum to 1.
    It warns the user and normalises proportionally, so the demo
    never goes blank in front of the doctor.
    """
    p = priors.astype(float).copy()
    total = float(p.sum())
    if total <= 0:
        # Fall back to equal probabilities rather than crashing.
        return pd.Series(1.0 / len(p), index=p.index), True, total
    if abs(total - 1.0) <= 1e-6:
        return p, False, total
    return p / total, True, total


DEFAULT_FIXED_COST = {
    "Park near Cairo Stadium": 25.0,
    "Downtown Fan Zone (Tahrir)": 30.0,
    "Regular spot in Maadi": 10.0,
    "Delivery apps only": 5.0,
}


def payoff_breakdown(payoff: pd.DataFrame, fixed_cost: pd.Series | dict) -> pd.DataFrame:
    """Split every net payoff into Revenue - Fixed cost.

    Revenue is *implied* by the payoff the team already validated:
        Revenue = Net payoff + Fixed cost
    Fixed cost is the same in every state for one alternative
    (permit + fuel + staff for that night). This answers the
    doctor's "where is the cost?" question without changing
    any payoff, EMV, or recommendation.
    """
    P = payoff.astype(float)
    if isinstance(fixed_cost, dict):
        cost = pd.Series(fixed_cost)
    else:
        cost = fixed_cost.astype(float)
    cost = cost.reindex(P.index).fillna(0.0)
    rows = []
    for alt in P.index:
        for state in P.columns:
            rows.append(
                {
                    "Alternative": alt,
                    "State": state,
                    "Revenue": float(P.loc[alt, state] + cost.loc[alt]),
                    "Fixed cost": float(cost.loc[alt]),
                    "Net payoff": float(P.loc[alt, state]),
                }
            )
    return pd.DataFrame(rows)


def sensitivity_win_prob(
    payoff: pd.DataFrame,
    priors: pd.Series,
    likelihood: pd.DataFrame,
    survey_cost: float,
) -> pd.DataFrame:
    """Sweep P(Egypt Wins) from 5% to 95%.

    The remaining probability is split between Draw / Loses in the
    same ratio as the user's original priors, so the sweep is a
    one-variable sensitivity test the team can explain in 20 seconds.
    Returns one row per win-probability with the EMV of every
    alternative, the EMV winner, EVSI and whether to buy the poll.
    """
    P = payoff.astype(float)
    states = list(P.columns)
    win_state = states[0]
    other = [s for s in states if s != win_state]
    base = priors.reindex(states).astype(float)
    base_other_total = float(base[other].sum()) if other else 0.0

    rows: list[dict] = []
    for w in np.arange(0.05, 0.951, 0.05):
        p = pd.Series(0.0, index=states, dtype=float)
        p[win_state] = float(w)
        for s in other:
            share = (float(base[s]) / base_other_total) if base_other_total > 0 else 1.0 / len(other)
            p[s] = (1.0 - float(w)) * share
        da = decision_analysis(P, p)
        dt = decision_tree(P, p, likelihood, survey_cost)
        row: dict = {"P(Egypt Wins)": round(float(w), 2)}
        for alt in P.index:
            row[f"EMV: {alt}"] = float(da["summary"].loc[alt, "EMV"])
        row["Best (EMV)"] = str(da["best"]["EMV"])
        row["EVSI"] = float(dt["evsi"])
        row["Buy poll?"] = bool(dt["buy_survey"])
        rows.append(row)
    return pd.DataFrame(rows)


def sensitivity_poll_cost(
    payoff: pd.DataFrame,
    priors: pd.Series,
    likelihood: pd.DataFrame,
    max_cost: float = 20.0,
) -> pd.DataFrame:
    """Sweep the poll cost. Break-even cost is exactly EVSI."""
    rows: list[dict] = []
    for c in np.arange(0.0, max_cost + 0.01, 1.0):
        dt = decision_tree(payoff, priors, likelihood, float(c))
        rows.append(
            {
                "Poll cost": float(c),
                "EVSI": float(dt["evsi"]),
                "EMV with poll (net)": float(dt["ev_survey_net"]),
                "EMV without poll": float(dt["ev_no_survey"]),
                "Buy poll?": bool(dt["buy_survey"]),
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Expert-feedback additions — Hurwicz, max-loss filter, Tornado, poll check.
# Core formulas above are untouched.
# ---------------------------------------------------------------------------

def hurwicz(payoff: pd.DataFrame, alpha: float) -> pd.DataFrame:
    """Hurwicz criterion: alpha * best + (1 - alpha) * worst, per alternative.

    alpha = 1 is pure Maximax (optimist), alpha = 0 is pure Maximin
    (pessimist). A slider on alpha lets the owner state their risk
    attitude explicitly, instead of hiding it inside EMV.
    """
    P = payoff.astype(float)
    a = float(min(1.0, max(0.0, alpha)))
    values = a * P.max(axis=1) + (1.0 - a) * P.min(axis=1)
    out = pd.DataFrame({"Best": P.max(axis=1), "Worst": P.min(axis=1), "Hurwicz": values})
    out["Rank"] = out["Hurwicz"].rank(ascending=False, method="min").astype(int)
    return out.sort_values("Hurwicz", ascending=False)


def filter_by_max_loss(payoff: pd.DataFrame, max_loss: float) -> pd.DataFrame:
    """Keep only alternatives whose worst case is no worse than -max_loss.

    max_loss is in thousand EGP, e.g. 30 means "I cannot afford to lose
    more than 30k in one night". Alternatives that can lose more are
    removed *before* ranking — a hard Risk constraint, not a weight.
    Returns a table with Alternative / Worst payoff / Kept?
    """
    P = payoff.astype(float)
    worst = P.min(axis=1)
    return pd.DataFrame(
        {
            "Alternative": list(P.index),
            "Worst payoff": [float(worst[a]) for a in P.index],
            "Kept?": [bool(worst[a] >= -float(max_loss)) for a in P.index],
        }
    )


def check_poll_reliability(likelihood: pd.DataFrame) -> list[str]:
    """Coherence checks for the poll. Returns a list of warnings (empty = OK).

    A sensible poll must be *more* likely to say Optimistic when Egypt
    actually wins than when Egypt loses. If P(Opt|Win) < P(Opt|Lose),
    the poll is reversed — it points the wrong way — and Bayes will
    actively mislead the decision.
    """
    warnings: list[str] = []
    try:
        opt = likelihood.loc["Optimistic poll"]
    except KeyError:
        return ["Poll table must have an 'Optimistic poll' row."]
    states = list(opt.index)
    if len(states) >= 2:
        if float(opt.iloc[0]) < float(opt.iloc[-1]):
            warnings.append(
                f"Reversed poll! P(Optimistic | {states[0]}) = {float(opt.iloc[0]):.2f} "
                f"is LOWER than P(Optimistic | {states[-1]}) = {float(opt.iloc[-1]):.2f}. "
                "This poll points the wrong way — fix the reliabilities before trusting Bayes."
            )
        elif not all(float(opt.iloc[i]) >= float(opt.iloc[i + 1]) for i in range(len(states) - 1)):
            warnings.append(
                "Poll reliability is not monotonic: P(Optimistic) should fall from Win → Draw → Lose. "
                "Check the sliders in Tab B."
            )
    return warnings


def tornado_data(payoff: pd.DataFrame, priors: pd.Series, pct: float = 0.20) -> pd.DataFrame:
    """Tornado sensitivity: vary ONE payoff cell by ±pct, keep the rest fixed.

    For each (alternative, state) cell, recompute that alternative's EMV
    at payoff*(1+pct) and payoff*(1-pct). Swing = EMV_high - EMV_low.
    The cell with the biggest swing is the number the whole decision
    depends on most — that is where the team should double-check its estimate.
    Sorted by Swing, largest first.
    """
    P = payoff.astype(float)
    p = priors.reindex(P.columns).astype(float)
    base_emv = P.mul(p, axis=1).sum(axis=1)
    rows: list[dict] = []
    for alt in P.index:
        for state in P.columns:
            high = P.copy()
            low = P.copy()
            high.loc[alt, state] = float(P.loc[alt, state]) * (1.0 + pct)
            low.loc[alt, state] = float(P.loc[alt, state]) * (1.0 - pct)
            emv_hi = float(high.loc[alt].mul(p).sum())
            emv_lo = float(low.loc[alt].mul(p).sum())
            # A swing is a distance, so it can never be negative. When the cell itself is a
            # loss (negative payoff), +20% makes the night worse, so the two EMVs swap places.
            emv_high, emv_low = max(emv_hi, emv_lo), min(emv_hi, emv_lo)
            rows.append(
                {
                    "Cell": f"{alt} — {state}",
                    "Alternative": str(alt),
                    "State": str(state),
                    "Base EMV": float(base_emv[alt]),
                    "EMV low": emv_low,
                    "EMV high": emv_high,
                    "Swing": emv_high - emv_low,
                }
            )
    out = pd.DataFrame(rows).sort_values("Swing", ascending=False).reset_index(drop=True)
    return out


# Numbers story — Win-night base case, so the doctor can audit one row by hand.
# Formula for every cell: Net = Customers x Avg bill x Gross margin (40%) - Fixed cost - Waste.
# There is NO single uniform rule: fan zones collapse on Draw/Lose (44-56% / 15-20%
# of Win crowd), Maadi regulars stay (89% / 78%), Delivery rises on a Loss (133%).
# Waste is 0 for Win/Draw; for a Lose night at the two big locations it is the
# prepared food written off (Stadium 28k, Downtown 57k). See NUMBERS_STORY.md.
NUMBERS_STORY = pd.DataFrame(
    [
        {"Alternative": "Park near Cairo Stadium", "Customers (Win)": 2400, "Avg bill (EGP)": 120, "Revenue (k EGP)": 288.0, "Gross profit 40% (k)": 115.2, "Fixed cost (k)": 25.0, "Net payoff — Win (k)": 90.0},
        {"Alternative": "Downtown Fan Zone (Tahrir)", "Customers (Win)": 3750, "Avg bill (EGP)": 120, "Revenue (k EGP)": 450.0, "Gross profit 40% (k)": 180.0, "Fixed cost (k)": 30.0, "Net payoff — Win (k)": 150.0},
        {"Alternative": "Regular spot in Maadi", "Customers (Win)": 1125, "Avg bill (EGP)": 100, "Revenue (k EGP)": 112.5, "Gross profit 40% (k)": 45.0, "Fixed cost (k)": 10.0, "Net payoff — Win (k)": 35.0},
        {"Alternative": "Delivery apps only", "Orders (Win)": 750, "Avg bill (EGP)": 150, "Revenue (k EGP)": 112.5, "Gross profit 40% (k)": 45.0, "Fixed cost (k)": 5.0, "Net payoff — Win (k)": 40.0},
    ]
)

# Full 12-cell reconciliation: implied Customers + stated Waste reproduces
# every payoff in the table (within rounding). Stadium Win is 90.2k before rounding.
IMPLIED_DEMAND = pd.DataFrame(
    [
        {"Alternative": "Park near Cairo Stadium", "State": "Egypt Wins", "Customers": 2400, "% of Win": 100, "Avg bill (EGP)": 120, "Gross profit 40% (k)": 115.2, "Fixed cost (k)": 25.0, "Waste (k)": 0.0, "Net payoff (k)": 90.0},
        {"Alternative": "Park near Cairo Stadium", "State": "Draw", "Customers": 1354, "% of Win": 56, "Avg bill (EGP)": 120, "Gross profit 40% (k)": 65.0, "Fixed cost (k)": 25.0, "Waste (k)": 0.0, "Net payoff (k)": 40.0},
        {"Alternative": "Park near Cairo Stadium", "State": "Egypt Loses", "Customers": 480, "% of Win": 20, "Avg bill (EGP)": 120, "Gross profit 40% (k)": 23.0, "Fixed cost (k)": 25.0, "Waste (k)": 28.0, "Net payoff (k)": -30.0},
        {"Alternative": "Downtown Fan Zone (Tahrir)", "State": "Egypt Wins", "Customers": 3750, "% of Win": 100, "Avg bill (EGP)": 120, "Gross profit 40% (k)": 180.0, "Fixed cost (k)": 30.0, "Waste (k)": 0.0, "Net payoff (k)": 150.0},
        {"Alternative": "Downtown Fan Zone (Tahrir)", "State": "Draw", "Customers": 1667, "% of Win": 44, "Avg bill (EGP)": 120, "Gross profit 40% (k)": 80.0, "Fixed cost (k)": 30.0, "Waste (k)": 0.0, "Net payoff (k)": 50.0},
        {"Alternative": "Downtown Fan Zone (Tahrir)", "State": "Egypt Loses", "Customers": 563, "% of Win": 15, "Avg bill (EGP)": 120, "Gross profit 40% (k)": 27.0, "Fixed cost (k)": 30.0, "Waste (k)": 57.0, "Net payoff (k)": -60.0},
        {"Alternative": "Regular spot in Maadi", "State": "Egypt Wins", "Customers": 1125, "% of Win": 100, "Avg bill (EGP)": 100, "Gross profit 40% (k)": 45.0, "Fixed cost (k)": 10.0, "Waste (k)": 0.0, "Net payoff (k)": 35.0},
        {"Alternative": "Regular spot in Maadi", "State": "Draw", "Customers": 1000, "% of Win": 89, "Avg bill (EGP)": 100, "Gross profit 40% (k)": 40.0, "Fixed cost (k)": 10.0, "Waste (k)": 0.0, "Net payoff (k)": 30.0},
        {"Alternative": "Regular spot in Maadi", "State": "Egypt Loses", "Customers": 875, "% of Win": 78, "Avg bill (EGP)": 100, "Gross profit 40% (k)": 35.0, "Fixed cost (k)": 10.0, "Waste (k)": 0.0, "Net payoff (k)": 25.0},
        {"Alternative": "Delivery apps only", "State": "Egypt Wins", "Customers": 750, "% of Win": 100, "Avg bill (EGP)": 150, "Gross profit 40% (k)": 45.0, "Fixed cost (k)": 5.0, "Waste (k)": 0.0, "Net payoff (k)": 40.0},
        {"Alternative": "Delivery apps only", "State": "Draw", "Customers": 667, "% of Win": 89, "Avg bill (EGP)": 150, "Gross profit 40% (k)": 40.0, "Fixed cost (k)": 5.0, "Waste (k)": 0.0, "Net payoff (k)": 35.0},
        {"Alternative": "Delivery apps only", "State": "Egypt Loses", "Customers": 1000, "% of Win": 133, "Avg bill (EGP)": 150, "Gross profit 40% (k)": 60.0, "Fixed cost (k)": 5.0, "Waste (k)": 0.0, "Net payoff (k)": 55.0},
    ]
)


def emv_flip_threshold(payoff: pd.DataFrame, priors: pd.Series) -> dict:
    """How much must the EMV winner's best cell fall to lose the lead?

    Takes the Tornado top cell (the EMV winner's highest-probability cell
    in practice: Downtown — Egypt Wins) and asks: by what % must that one
    payoff fall for the runner-up's EMV to overtake it, everything else fixed?
    At the defaults: Downtown EMV 67.5, runner-up Stadium 45.0, gap 22.5,
    P(Win) 0.45, so the payoff must fall by 22.5 / 0.45 = 50k, from 150 to 100,
    i.e. -33.3%. Returns {} if there is no clear winner / runner-up.
    """
    P = payoff.astype(float)
    p = priors.reindex(P.columns).astype(float)
    emv = P.mul(p, axis=1).sum(axis=1).sort_values(ascending=False)
    if len(emv) < 2:
        return {}
    winner, runner_up = str(emv.index[0]), str(emv.index[1])
    gap = float(emv.iloc[0] - emv.iloc[1])
    if gap <= 0:
        return {}
    # The winner's cell with the largest probability-weighted contribution.
    contrib = P.loc[winner] * p
    state = str(contrib.idxmax())
    prob = float(p[state])
    value = float(P.loc[winner, state])
    if prob <= 0 or value == 0:
        return {}
    delta = gap / prob
    return {
        "winner": winner,
        "runner_up": runner_up,
        "gap": gap,
        "cell": f"{winner} — {state}",
        "state": state,
        "payoff": value,
        "prob": prob,
        "delta": delta,
        "new_payoff": value - delta,
        "pct_change": -delta / abs(value) * 100.0,
    }



def _q(text: str) -> str:
    return str(text).replace('"', "'")


def tree_dot(res: dict, payoff: pd.DataFrame, priors: pd.Series, expand: bool = False) -> str:
    """Graphviz DOT source of the decision tree (square = decision, circle = chance)."""
    P = payoff.astype(float)
    pri = priors.reindex(P.columns)
    G, R = "#2e7d32", "#9e9e9e"          # green = optimal path, grey = others
    lines = [
        "digraph T {",
        "rankdir=LR; nodesep=0.25; ranksep=0.8;",
        'node [fontname="Helvetica", fontsize=11]; edge [fontname="Helvetica", fontsize=10];',
        f'root [shape=box, style=filled, fillcolor="#fff3cd", label="Decision 1\\nBuy fan poll?\\nEMV = {res["ev_optimal"]:.1f}"];',
    ]

    def alt_block(prefix, emv_series, best, post, on_path):
        for i, a in enumerate(P.index):
            nid = f"{prefix}_a{i}"
            is_best = a == best
            col = G if (on_path and is_best) else R
            pen = 3 if (on_path and is_best) else 1
            lines.append(
                f'{nid} [shape=circle, label="{emv_series[a]:.1f}", color="{col}", penwidth={pen}];'
            )
            lines.append(
                f'{prefix} -> {nid} [label="{_q(a)}", color="{col}", penwidth={pen}];'
            )
            if expand:
                for j, s in enumerate(P.columns):
                    lid = f"{nid}_s{j}"
                    lines.append(
                        f'{lid} [shape=plaintext, label="{P.loc[a, s]:.0f}"];'
                    )
                    lines.append(
                        f'{nid} -> {lid} [label="{_q(s)}\\n p={post[s]:.2f}", color="{R}"];'
                    )

    # No-survey branch
    no_col = G if not res["buy_survey"] else R
    lines.append(
        f'ns [shape=box, style=filled, fillcolor="#e8f0fe", label="Decision 2\\nChoose location\\nEMV = {res["ev_no_survey"]:.1f}", color="{no_col}", penwidth=2];'
    )
    lines.append(f'root -> ns [label="No poll\\n(0)", color="{no_col}", penwidth=2];')
    alt_block("ns", res["emv_prior"], res["best_no_survey"], pri, not res["buy_survey"])

    # Survey branch
    yes_col = G if res["buy_survey"] else R
    lines.append(
        f'sv [shape=circle, label="Poll\\n{res["ev_survey_gross"]:.1f}", color="{yes_col}", penwidth=2];'
    )
    lines.append(
        f'root -> sv [label="Buy poll\\n(-{res["survey_cost"]:.0f})", color="{yes_col}", penwidth=2];'
    )
    for k, s in enumerate(res["p_signal"].index):
        did = f"sv{k}"
        lines.append(
            f'{did} [shape=box, style=filled, fillcolor="#e8f0fe", label="Decision 2\\nEMV = {res["emv_after"][s].max():.1f}", color="{yes_col}"];'
        )
        lines.append(
            f'sv -> {did} [label="{_q(s)}\\np={res["p_signal"][s]:.2f}", color="{yes_col}"];'
        )
        alt_block(did, res["emv_after"][s], res["best_after"][s], res["posterior"].loc[s], res["buy_survey"])
    lines.append("}")
    return "\n".join(lines)


def tree_text(res: dict, payoff: pd.DataFrame, priors: pd.Series) -> str:
    """Plain-text fallback for the tree, used only if Graphviz is unavailable.

    The demo never shows a blank chart: if Graphviz fails, the user
    still sees the full strategy in words.
    """
    lines = [
        f"DECISION 1 — Buy the fan poll?  Best EMV = {res['ev_optimal']:.1f} thousand EGP",
        "",
        f"→ No poll: go to {res['best_no_survey']}  (EMV {res['ev_no_survey']:.1f})",
        f"→ Buy poll (cost {res['survey_cost']:.1f}):",
    ]
    for signal, best in res["best_after"].items():
        lines.append(
            f"   • If the poll is {signal} "
            f"(P = {res['p_signal'][signal]:.2f}): go to {best} "
            f"(EMV {res['emv_after'][signal].max():.1f})"
        )
    lines.append("")
    lines.append(
        f"EVSI = {res['evsi']:.1f} — buy the poll only if EVSI > cost. "
        f"Here {'EVSI > cost, so BUY.' if res['buy_survey'] else 'EVSI <= cost, so SKIP.'}"
    )
    return "\n".join(lines)
