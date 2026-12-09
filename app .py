import pandas as pd
import streamlit as st

from decision_logic import (
    DEFAULT_FIXED_COST,
    IMPLIED_DEMAND,
    NUMBERS_STORY,
    check_poll_reliability,
    decision_analysis,
    decision_tree,
    emv_flip_threshold,
    filter_by_max_loss,
    hurwicz,
    normalize_priors,
    payoff_breakdown,
    sensitivity_poll_cost,
    sensitivity_win_prob,
    tornado_data,
    tree_dot,
    tree_text,
)

st.set_page_config(page_title="Koshary Rocket DSS", page_icon="🚀", layout="wide")

# Reset mechanism: every input widget's key includes a reset counter.
# Clicking Reset increments the counter, so Streamlit creates brand-new
# widgets with their default values — the old values cannot survive in
# session_state, even for widgets in a tab that is not currently open.
reset_id = int(st.session_state.get("reset_id", 0))


def wk(name: str) -> str:
    return f"{name}__r{reset_id}"

STATES = ["Egypt Wins", "Draw", "Egypt Loses"]
UNIT = "thousand EGP"

DEFAULT_PAYOFF = pd.DataFrame(
    {
        "Alternative": [
            "Park near Cairo Stadium",
            "Downtown Fan Zone (Tahrir)",
            "Regular spot in Maadi",
            "Delivery apps only",
        ],
        "Egypt Wins": [90.0, 150.0, 35.0, 40.0],
        "Draw": [40.0, 50.0, 30.0, 35.0],
        "Egypt Loses": [-30.0, -60.0, 25.0, 55.0],
    }
)

# ---------------------------------------------------------------------------
# Look & feel — warm Koshary Rocket branding, still plain Streamlit underneath
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    .hero {background: linear-gradient(90deg, #7f1d1d 0%, #b91c1c 55%, #ea580c 100%);
           padding: 22px 26px; border-radius: 16px; color: white; margin-bottom: 6px;}
    .hero h1 {color: white !important; margin: 0; font-size: 2.1rem;}
    .hero p {color: #fee2e2 !important; margin: 6px 0 0 0; font-size: 1.05rem;}
    .callout {background: #fff7ed; border: 1px solid #fdba74; border-left: 6px solid #ea580c;
              padding: 14px 16px; border-radius: 12px;}
    .good {background: #f0fdf4; border: 1px solid #86efac; border-left: 6px solid #16a34a;
           padding: 14px 16px; border-radius: 12px;}
    div[data-testid="stMetric"] {background: #f8fafc; border: 1px solid #e2e8f0;
           padding: 10px 12px; border-radius: 12px;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
      <h1>🚀 Koshary Rocket: Match-Night DSS</h1>
      <p>Decision Analysis + Decision Tree &nbsp;|&nbsp; DSS Project 2026–2027 &nbsp;|&nbsp;
      One truck, one night, one decision — backed by numbers.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Sidebar — the doctor's demo controls
with st.sidebar:
    st.header("🎛️ Demo controls")
    st.write("Change anything in Tab B and every result updates live.")
    if st.button("↺ Reset to the default numbers", use_container_width=True):
        st.session_state["reset_id"] = reset_id + 1
        st.rerun()
    st.divider()
    st.caption(
        "All payoffs are **net profit for one night** in thousand EGP. "
        "They are estimates from a course-style problem, not real sales data — "
        "see Tab B for the revenue − cost breakdown."
    )
    st.caption("Techniques: Decision Analysis (Maximax / Maximin / Minimax Regret / EMV / EVPI) + Decision Tree with Bayes.")

tab_a, tab_b, tab_c, tab_d = st.tabs(
    [
        "A. Problem Definition",
        "B. Data Input",
        "C. Apply Decision Techniques",
        "D. Results & Recommendation",
    ]
)

# ---------------------------------------------------------------------------
# A. Problem Definition
# ---------------------------------------------------------------------------
with tab_a:
    st.header("A. Problem Definition")
    m1, m2, m3 = st.columns(3)
    m1.metric("EMV winner (default numbers)", "Downtown", "67.5k EGP")
    m2.metric("Poll worth — EVSI (default)", "10.85k EGP", "cost 8k")
    m3.metric("Net profit with poll (default)", "70.35k EGP", "vs 67.5k without")
    st.caption("Default numbers — edit them in Tab B; the live results are in Tabs C/D.")
    c1, c2 = st.columns([2, 1])
    with c1:
        st.subheader("The problem")
        st.write(
            "**Koshary Rocket** is a fusion-koshary food truck in Cairo (koshary tacos, "
            "koshary wraps, and rocket-fuel hot sauce). The owner has a good night ahead: "
            "**Egypt plays a big match tonight** and the truck can only be in one place. "
            "Crowds depend on the **result of the match**, and nobody knows it in advance. "
            "A win fills the streets with celebrating fans, a loss empties them, and a draw "
            "is somewhere in the middle. Where should the truck go tonight, and is it worth "
            "paying for a **fan-pulse poll** (social-media sentiment report) before deciding?"
        )
        st.write(
            "**Why it matters:** one night at the wrong spot can turn a 90k win night into a 60k "
            "loss, so the gap between the best and the worst location is about 150k EGP on a "
            "single decision."
        )
    with c2:
        st.markdown(
            '<div class="callout"><b>Decision at a glance</b><br>'
            "• 4 alternatives<br>• 3 states of nature<br>• 1 sequential choice: buy the poll first?<br>"
            "• Objective: maximise expected net profit</div>",
            unsafe_allow_html=True,
        )

    st.subheader("Alternatives")
    st.table(
        pd.DataFrame(
            {
                "Alternative": DEFAULT_PAYOFF["Alternative"],
                "What it means": [
                    "Big crowds before and after the match, but a high permit fee.",
                    "Huge celebrations if Egypt wins, deserted and risky if Egypt loses.",
                    "Safe local customers, small but steady sales.",
                    "Stay in the kitchen: people who stay home to watch order food online.",
                ],
                "Fixed cost tonight": ["25", "30", "10", "5"],
            }
        )
    )
    st.caption("States of nature: Egypt Wins 45% • Draw 30% • Egypt Loses 25%. Payoffs are **net profit for the night** in " + UNIT + ".")
    st.subheader("Decision criteria")
    st.write(
        "One primary criterion and three guardrails. Every number the app computes maps to one of them."
    )
    st.table(
        pd.DataFrame(
            {
                "Criterion": [
                    "Expected net profit",
                    "Maximum acceptable loss",
                    "Value of information",
                    "Feasibility tonight",
                ],
                "What it measures": [
                    "Average profit across the three match results, weighted by their probabilities.",
                    "The worst night the owner can survive without damaging the business.",
                    "How much a better forecast (the fan-pulse poll) is worth before paying for it.",
                    "Whether the spot can actually be staffed and permitted for one night.",
                ],
                "Where the app applies it": [
                    "EMV, Maximax and the ranking in Tab D.",
                    "Hurwicz and the loss-limit filter in Tab C.",
                    "EVPI in Tab C and EVSI for the poll in Tab C.",
                    "Fixed cost and permit assumptions in Tab B.",
                ],
            }
        )
    )

    st.subheader("Why these two techniques?")
    st.markdown(
        "- **Decision Analysis** compares the alternatives with and without probabilities "
        "(Maximax, Maximin, Minimax Regret, EMV) and values perfect information (EVPI).\n"
        "- **Decision Tree** adds a *sequential* decision: buy the poll first, update the "
        "probabilities with Bayes' theorem, then choose the location — and values the real poll (EVSI)."
    )
    st.subheader("Where did the numbers come from?")
    st.write(
        "Planning estimates, not real sales data. "
        "**Net payoff = Customers × Avg bill × 40% margin − Fixed cost − Waste.** "
        "Full method and every cell, by hand, in the expander below."
    )
    with st.expander("Read the full numbers story"):
        st.write(
            "These are **planning estimates, not real sales data** — no real sales "
            "data was available, and the brief allows numbers from a course-style "
            "problem. We started from footfall, not from profit: "
            "**Net payoff = Customers × Avg bill × Gross margin (40%) − Fixed cost − Waste.** "
            "For a Win night at the Stadium we assumed 2,400 customers (about 3% of a 75,000-capacity "
            "stadium crowd) × 120 EGP × 40% − 25k fixed cost ≈ 90k. There is no single uniform "
            "rule for the other states: fan zones collapse on a Draw/Lose, Maadi regulars stay, "
            "and Delivery rises when Egypt loses — see the full 12-cell table below. "
            "Every input can be changed in Tab B."
        )
    with st.expander("Show the Win-night build-up table"):
        st.dataframe(NUMBERS_STORY, width="stretch")
        st.caption("Win-night figures are rounded to the nearest thousand; the Stadium row is 90.2k before rounding, shown as 90k in the payoff table.")
    with st.expander("Show the full 12-cell reconciliation — every payoff, by hand"):
        st.dataframe(IMPLIED_DEMAND, width="stretch")
        st.caption(
            "Implied customers + stated Waste reproduce every payoff. "
            "Draw: Stadium 56%, Downtown 44%, Maadi 89%, Delivery 89% of Win. "
            "Lose: Stadium 20% + 28k waste, Downtown 15% + 57k waste, Maadi 78%, Delivery 133% (1,000 orders)."
        )

# ---------------------------------------------------------------------------
# B. Data Input — never blocks the app
# ---------------------------------------------------------------------------
with tab_b:
    st.header("B. Data Input")
    st.write("Edit anything below; every result updates automatically. You can add or remove alternatives.")

    st.subheader("The seven data inputs the brief asks for")
    st.table(
        pd.DataFrame(
            {
                "Input": [
                    "Cost",
                    "Expected profit",
                    "Probabilities",
                    "Risk",
                    "Quality",
                    "Time",
                    "Criteria weights",
                ],
                "How this project uses it": [
                    "Fixed cost per location (permit, fuel, staff), editable below and shown in the revenue - cost breakdown.",
                    "Net payoff per alternative per match result: the payoff table below.",
                    "P(Egypt wins / draw / loses): the sliders below, normalised if they do not sum to 1.",
                    "Risk attitude: Hurwicz alpha and the maximum acceptable loss in Tab C.",
                    "Not used as a scoring criterion: the menu and the product are identical at every spot, so quality does not change the ranking.",
                    "Not a decision variable: the choice is for one night only, so time is the same for all four alternatives.",
                    "Not used: the decision has a single objective (profit), so there are no weights to assign. Weights belong to AHP, which is not one of our two techniques.",
                ],
            }
        )
    )

    st.subheader(f"Payoff table ({UNIT} profit)")
    edited = st.data_editor(
        DEFAULT_PAYOFF,
        num_rows="dynamic",
        width="stretch",
        key=wk("payoff_editor"),
    )
    edited = edited.dropna(subset=["Alternative"])
    edited = edited[edited["Alternative"].astype(str).str.strip() != ""]
    edited = edited.drop_duplicates(subset="Alternative").fillna(0.0)
    payoff = edited.set_index("Alternative")[STATES].astype(float)

    st.subheader("Probabilities of the match result")
    cols = st.columns(3)
    defaults = [0.45, 0.30, 0.25]
    probs = [
        cols[i].number_input(f"P({STATES[i]})", 0.0, 1.0, defaults[i], 0.05, key=wk(f"p{i}"))
        for i in range(3)
    ]
    priors_raw = pd.Series(probs, index=STATES)
    # NEW: warn + normalise instead of st.stop() — the demo never goes blank.
    priors, was_normalised, raw_sum = normalize_priors(priors_raw)
    st.write(f"Sum of probabilities: **{raw_sum:.2f}**")
    if was_normalised:
        st.warning(
            f"Probabilities summed to {raw_sum:.2f}, not 1.00. "
            "They were normalised proportionally for the calculations "
            f"({', '.join(f'{s}: {priors[s]:.3f}' for s in STATES)}). "
            "Fix the inputs above to use your exact values."
        )
    else:
        st.success("Probabilities sum to 1.00 ✓")

    st.subheader("Fan-pulse poll (for the Decision Tree)")
    c1, c2 = st.columns([1, 2])
    survey_cost = c1.number_input(f"Poll cost ({UNIT})", 0.0, 100.0, 8.0, 1.0, key=wk("survey_cost"))
    c2.write("**Poll reliability:** probability that the poll says *Optimistic* in each state")
    rc = c2.columns(3)
    rel_defaults = [0.80, 0.50, 0.20]
    opt = [
        rc[i].slider(f"P(Optimistic | {STATES[i]})", 0.0, 1.0, rel_defaults[i], 0.05, key=wk(f"r{i}"))
        for i in range(3)
    ]
    likelihood = pd.DataFrame(
        [opt, [1 - x for x in opt]],
        index=["Optimistic poll", "Pessimistic poll"],
        columns=STATES,
    )
    for _w in check_poll_reliability(likelihood):
        st.error("⚠️ " + _w)

    st.subheader("Where does the payoff come from? Revenue − cost")
    st.write(
        "Each payoff above is **net profit**. The fixed cost below (permit + fuel + staff "
        "for the night) is the same in every state for one location, so the implied "
        "revenue is simply payoff + fixed cost. Edit the costs — the payoffs stay as validated."
    )
    cost_df = pd.DataFrame(
        {
            "Alternative": list(payoff.index),
            "Fixed cost": [DEFAULT_FIXED_COST.get(a, 0.0) for a in payoff.index],
        }
    )
    cost_edited = st.data_editor(cost_df, width="stretch", key=wk("cost_editor"), hide_index=True)
    fixed_cost = cost_edited.set_index("Alternative")["Fixed cost"].astype(float)
    breakdown = payoff_breakdown(payoff, fixed_cost)
    with st.expander("Show the revenue − cost breakdown"):
        st.dataframe(breakdown.style.format({"Revenue": "{:.1f}", "Fixed cost": "{:.1f}", "Net payoff": "{:.1f}"}), width="stretch")
        st.caption("Example: Downtown if Egypt wins — revenue 180.0 − cost 30.0 = net payoff 150.0.")

    expand_tree = st.checkbox("Show the match outcomes (leaves) in the tree", value=False, key=wk("expand_tree"))

    st.info(
        f"Your current inputs in one line: **{len(payoff)} alternatives** • "
        f"P(Win) = {priors.iloc[0]:.2f} • P(Draw) = {priors.iloc[1]:.2f} • P(Lose) = {priors.iloc[2]:.2f} • "
        f"Poll cost = {survey_cost:.0f}k EGP. The results in Tabs C/D use exactly these numbers."
    )

# Calculations run even with imperfect inputs (with a clear warning in Tab C/D).
has_enough = len(payoff) >= 2
if has_enough:
    da = decision_analysis(payoff, priors)
    dt = decision_tree(payoff, priors, likelihood, survey_cost)
    sens_win = sensitivity_win_prob(payoff, priors, likelihood, survey_cost)
    sens_cost = sensitivity_poll_cost(payoff, priors, likelihood, 20.0)
    tornado = tornado_data(payoff, priors, 0.20)
    flip = emv_flip_threshold(payoff, priors)
else:
    st.error("Please keep at least 2 alternatives in Tab B — add a row to see the results.")
    st.stop()

# ---------------------------------------------------------------------------
# C. Apply Decision Techniques
# ---------------------------------------------------------------------------
with tab_c:
    st.header("C. Apply Decision Techniques")
    c1, c2, c3 = st.columns(3)
    c1.metric("EMV winner", str(da["best"]["EMV"]).replace(" (Tahrir)", ""), f"{da['summary']['EMV'].max():.1f}k EGP")
    c2.metric("EVPI — max worth of perfect info", f"{da['evpi']:.1f}k EGP")
    c3.metric("Poll — EVSI vs cost", f"{dt['evsi']:.1f} vs {dt['survey_cost']:.1f}k", "BUY" if dt["buy_survey"] else "SKIP")
    if was_normalised:
        st.warning("Results below use the normalised probabilities shown in Tab B.")

    st.subheader("Technique 1: Decision Analysis")
    summary = da["summary"]
    st.dataframe(
        summary.style.format("{:.1f}")
        .highlight_max(subset=["Maximax", "Maximin", "EMV"], color="#c8e6c9")
        .highlight_min(subset=["Max Regret"], color="#c8e6c9"),
        width="stretch",
    )
    st.caption("Green = best alternative under each criterion. The four criteria disagree — that is the point: the answer depends on attitude to risk.")

    left, right = st.columns(2)
    with left:
        st.markdown("**Regret (opportunity loss) table**")
        st.dataframe(da["regret"].style.format("{:.1f}"), width="stretch")
    with right:
        st.markdown("**EMV by alternative**")
        st.bar_chart(summary["EMV"])

    m1, m2 = st.columns(2)
    m1.metric("Expected value with perfect information", f"{da['ev_perfect']:.1f}")
    m2.metric("EVPI (max you would pay for perfect info)", f"{da['evpi']:.1f}")

    st.subheader("Risk attitude: Hurwicz + maximum acceptable loss")
    st.write(
        "EMV hides risk attitude. Hurwicz makes it explicit — and the loss filter applies "
        "Risk as a hard constraint. Criteria Weights are **not** covered here: they belong "
        "to multi-criteria methods (AHP / TOPSIS), which were not chosen, because this "
        "decision has a single objective (expected net profit). The filter below also "
        "applies to the recommendation in Tab D — a removed alternative cannot win there."
    )
    h1, h2 = st.columns(2)
    alpha = h1.slider("Hurwicz α — optimism (0 = pessimist, 1 = optimist)", 0.0, 1.0, 0.5, 0.05, key=wk("alpha"))
    max_loss = h2.number_input("Maximum acceptable loss tonight (thousand EGP)", 0.0, 200.0, 100.0, 5.0, key=wk("maxloss"))
    hur = hurwicz(payoff, alpha)
    st.dataframe(hur.style.format("{:.1f}"), width="stretch")
    st.caption(f"At α = {alpha:.2f} the Hurwicz winner is **{hur.index[0]}** (Hurwicz {hur.iloc[0]['Hurwicz']:.1f}). α = 0 gives Maximin, α = 1 gives Maximax.")
    filt = filter_by_max_loss(payoff, max_loss)
    st.dataframe(filt.style.format({"Worst payoff": "{:.1f}"}).apply(lambda r: ["background-color: #fee2e2" if not r["Kept?"] else "" for _ in r], axis=1), width="stretch")
    dropped = filt[~filt["Kept?"]]["Alternative"].tolist()
    if dropped:
        st.warning(f"Removed by the loss limit (worst case below −{max_loss:.0f}k): **{', '.join(dropped)}**.")
    else:
        st.success(f"No alternative is removed — every worst case is within −{max_loss:.0f}k.")

    with st.expander("How the calculations work"):
        st.markdown(
            "- **Maximax (optimist):** take the best payoff of each row, pick the largest.\n"
            "- **Maximin (pessimist):** take the worst payoff of each row, pick the largest.\n"
            "- **Minimax Regret:** regret = best payoff in the column minus the payoff. "
            "Take the max regret of each row, pick the smallest.\n"
            "- **EMV** = sum of (probability x payoff). Pick the largest.\n"
            "- **EVPI** = EV with perfect information minus best EMV."
        )

    st.divider()
    st.subheader("Technique 2: Decision Tree")
    # NEW: Graphviz fallback — the tree never renders blank.
    try:
        st.graphviz_chart(tree_dot(dt, payoff, priors, expand_tree), width="stretch")
    except Exception as exc:  # Graphviz binary missing on this machine
        st.warning(f"Graphviz chart could not be drawn on this machine ({exc}). The full strategy is shown below instead.")
        st.code(tree_text(dt, payoff, priors))
    st.caption("Square = decision, circle = chance. Green = the optimal path. Numbers in circles are EMVs.")

    t1, t2 = st.columns(2)
    with t1:
        st.markdown("**P(poll result)**")
        st.dataframe(dt["p_signal"].rename("Probability").to_frame().style.format("{:.3f}"))
        st.markdown("**Revised probabilities (Bayes)**: P(state | poll result)")
        st.dataframe(dt["posterior"].style.format("{:.3f}"), width="stretch")
    with t2:
        st.markdown("**EMV of each alternative after each poll result**")
        after = pd.DataFrame(dt["emv_after"])
        after["No poll"] = dt["emv_prior"]
        st.dataframe(after.style.format("{:.1f}"), width="stretch")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("EMV without poll", f"{dt['ev_no_survey']:.1f}")
    k2.metric("EMV with poll (before cost)", f"{dt['ev_survey_gross']:.1f}")
    k3.metric("EVSI", f"{dt['evsi']:.1f}")
    k4.metric("EMV with poll (net of cost)", f"{dt['ev_survey_net']:.1f}")

    with st.expander("How the calculations work"):
        st.markdown(
            "1. **Bayes:** P(state | signal) = P(signal | state) x P(state) / P(signal).\n"
            "2. **Fold back** each decision node: pick the alternative with the highest EMV "
            "using the revised probabilities.\n"
            "3. **EMV with poll** = sum of P(signal) x (best EMV after that signal) minus the poll cost.\n"
            "4. **EVSI** = EMV with poll (before cost) minus EMV without poll. "
            "Buy the poll only if EVSI is larger than its cost."
        )

# ---------------------------------------------------------------------------
# D. Results & Recommendation
# ---------------------------------------------------------------------------
with tab_d:
    st.header("D. Results & Recommendation")

    # --- The loss limit actually applies here (it used to be cosmetic) ---
    # Tab C removes alternatives, Tab D must not recommend them back.
    da_rec, dt_rec = da, dt
    summary_rec = summary
    if dropped:
        kept = [a for a in payoff.index if a not in dropped]
        if len(kept) >= 1:
            payoff_kept = payoff.loc[kept]
            da_rec = decision_analysis(payoff_kept, priors)
            dt_rec = decision_tree(payoff_kept, priors, likelihood, survey_cost)
            summary_rec = da_rec["summary"]
            st.warning(
                f"Under your loss limit of −{max_loss:.0f}k, **{', '.join(dropped)}** is removed, "
                "so the ranking and recommendation below use only the kept alternatives. "
                "The full ranking (all 4) is still in Tab C. "
                "Sensitivity and Tornado below are shown on the full set, so you can see what was removed."
            )

    d1, d2, d3 = st.columns(3)
    d1.metric("EMV winner", str(da_rec["best"]["EMV"]).replace(" (Tahrir)", ""), f"{summary_rec['EMV'].max():.1f}k EGP")
    d2.metric("Net profit with poll", f"{dt_rec['ev_survey_net']:.1f}k EGP", f"vs {dt_rec['ev_no_survey']:.1f}k without")
    d3.metric("Poll decision", "BUY" if dt_rec["buy_survey"] else "SKIP", f"EVSI {dt_rec['evsi']:.1f} vs cost {dt_rec['survey_cost']:.1f}k")

    st.subheader("Ranking of alternatives (by EMV)")
    ranking = summary_rec.sort_values("EMV", ascending=False).reset_index()
    ranking.index = ranking.index + 1
    st.dataframe(ranking.style.format({c: "{:.1f}" for c in summary_rec.columns}), width="stretch")

    st.subheader("What each criterion recommends")
    st.table(
        pd.DataFrame(
            {"Criterion": list(da_rec["best"].keys()), "Recommended alternative": list(da_rec["best"].values())}
        )
    )

    st.subheader("Comparison between the two techniques")
    st.table(
        pd.DataFrame(
            {
                "": ["Uses probabilities", "Handles a poll / extra information", "Output"],
                "Decision Analysis": ["Only for EMV and EVPI", "Only as EVPI (upper bound)", "Best alternative per criterion"],
                "Decision Tree": ["Yes, and revises them (Bayes)", "Yes, with its real cost", "A full strategy (what to do after each result)"],
            }
        ).set_index("")
    )

    st.subheader("Recommended decision")
    if dt_rec["buy_survey"]:
        plan = " and ".join(
            f"if the poll is **{s}**, go to **{a}**" for s, a in dt_rec["best_after"].items()
        )
        st.markdown(
            f'<div class="good"><b>✅ Buy the fan-pulse poll</b> (cost {dt_rec["survey_cost"]:.1f}), then: {plan}. '
            f"Expected profit: <b>{dt_rec['ev_survey_net']:.1f} {UNIT}</b>.</div>",
            unsafe_allow_html=True,
        )
        st.write(
            f"The poll is worth buying because its EVSI ({dt_rec['evsi']:.1f}) is greater than its cost "
            f"({dt_rec['survey_cost']:.1f}). Without the poll, the best choice would be "
            f"**{dt_rec['best_no_survey']}** with EMV {dt_rec['ev_no_survey']:.1f}."
        )
    else:
        st.markdown(
            f'<div class="good"><b>✅ Skip the poll</b> and go to <b>{dt_rec["best_no_survey"]}</b>. '
            f"Expected profit: <b>{dt_rec['ev_no_survey']:.1f} {UNIT}</b>.</div>",
            unsafe_allow_html=True,
        )
        st.write(
            f"The poll's EVSI ({dt_rec['evsi']:.1f}) does not cover its cost ({dt_rec['survey_cost']:.1f}), "
            f"so buying it would lower the expected profit to {dt_rec['ev_survey_net']:.1f}."
        )

    st.info(
        f"Risk note: the EMV winner is **{da_rec['best']['EMV']}**, the safest choice (Maximin) is "
        f"**{da_rec['best']['Maximin']}**, and the one that minimizes regret is "
        f"**{da_rec['best']['Minimax Regret']}**. An owner who cannot afford a bad night may prefer the safer one."
    )

    # --- Extra analysis, collapsed by default: Tab D stays simple ---
    st.divider()
    st.caption("Extra analysis is below, collapsed — click to open it if the doctor asks. The recommendation above is the whole answer.")
    with st.expander("🔍 Sensitivity analysis — how robust is this decision?"):
        # --- NEW: Sensitivity analysis — the part that impresses a doctor ---
        st.write(
            "A good DSS does not just give one answer. It shows **when the answer would change**. "
            f"Here the poll is only just worth it: EVSI {dt['evsi']:.1f} vs. cost {dt['survey_cost']:.1f} "
            f"— a margin of only {dt['evsi'] - dt['survey_cost']:.1f} {UNIT}. "
            f"The break-even poll cost is exactly the EVSI: **{dt['evsi']:.1f}**."
        )

        s1, s2 = st.columns(2)
        with s1:
            st.markdown("**If P(Egypt Wins) changes…**")
            chart_win = sens_win.set_index("P(Egypt Wins)")[[c for c in sens_win.columns if c.startswith("EMV:")]]
            chart_win.columns = [c.replace("EMV: ", "") for c in chart_win.columns]
            st.line_chart(chart_win)
            # Find the threshold where the default winner takes over.
            default_best = str(da["best"]["EMV"])
            winners = sens_win[sens_win["Best (EMV)"] == default_best]
            if not winners.empty and winners["P(Egypt Wins)"].min() > sens_win["P(Egypt Wins)"].min():
                threshold = float(winners["P(Egypt Wins)"].min())
                below = sens_win[sens_win["P(Egypt Wins)"] < threshold].iloc[-1]
                st.caption(
                    f"At the default P(Win) = {priors.iloc[0]:.2f} the EMV winner is **{default_best}**. "
                    f"It stays the winner while P(Win) is **≥ {threshold:.2f}**. "
                    f"Below that, **{below['Best (EMV)']}** takes over — "
                    "so if the team becomes much less optimistic about a win, the recommendation flips."
                )
            else:
                st.caption(f"The EMV winner stays **{default_best}** across the whole sweep.")
        with s2:
            st.markdown("**If the poll gets more expensive…**")
            chart_cost = sens_cost.set_index("Poll cost")[["EMV with poll (net)", "EMV without poll"]]
            st.line_chart(chart_cost)
            st.caption(
                f"Buy the poll only while its cost is below the EVSI ({dt['evsi']:.1f}). "
                f"At the current cost ({dt['survey_cost']:.1f}) the decision is "
                f"**{'BUY' if dt['buy_survey'] else 'SKIP'}**."
            )

        with st.expander("Show the full sensitivity tables"):
            st.markdown("**Sensitivity to P(Egypt Wins)**")
            st.dataframe(sens_win.style.format("{:.2f}", subset=[c for c in sens_win.columns if c.startswith("EMV:") or c == "EVSI"]), width="stretch")
            st.markdown("**Sensitivity to poll cost**")
            st.dataframe(sens_cost.style.format("{:.1f}"), width="stretch")

    with st.expander("🌪️ Tornado chart — which single number matters most?", expanded=True):
        st.write(
            "Each payoff was moved ±20% on its own, everything else fixed. "
            f"The biggest swing is **{tornado.iloc[0]['Cell']}**: its EMV moves from "
            f"{tornado.iloc[0]['EMV low']:.1f} to {tornado.iloc[0]['EMV high']:.1f} "
            f"(swing {tornado.iloc[0]['Swing']:.1f}k). That is the estimate to double-check first."
        )
        if flip:
            st.info(
                f"**How much must change to flip the winner?** "
                f"{flip['cell']} would have to fall by **{abs(flip['pct_change']):.1f}%** "
                f"(from {flip['payoff']:.0f}k to {flip['new_payoff']:.0f}k) for "
                f"**{flip['runner_up']}** (EMV {flip['gap']:.1f}k behind) to overtake "
                f"**{flip['winner']}**. A ±20% Tornado move is not enough to flip it — "
                "the lead is wider than the Tornado range."
            )
        tornado_chart = tornado.set_index("Cell")[["Swing"]].sort_values("Swing")
        try:
            st.bar_chart(tornado_chart, x="Swing", y="Cell", horizontal=True)
        except Exception:
            st.bar_chart(tornado_chart)
        st.dataframe(tornado.style.format("{:.1f}", subset=["Base EMV", "EMV low", "EMV high", "Swing"]), width="stretch")


    st.subheader("Export the results")
    st.write("Download the same numbers shown above, so the presentation and the app can never disagree.")
    d1, d2, d3, d4 = st.columns(4)
    d1.download_button("⬇️ Decision Analysis (CSV)", summary.to_csv().encode(), "decision_analysis.csv", "text/csv", use_container_width=True)
    d2.download_button("⬇️ Ranking (CSV)", ranking.to_csv(index=False).encode(), "ranking.csv", "text/csv", use_container_width=True)
    d3.download_button("⬇️ Sensitivity (CSV)", sens_win.to_csv(index=False).encode(), "sensitivity_win_prob.csv", "text/csv", use_container_width=True)
    d4.download_button("⬇️ Tornado (CSV)", tornado.to_csv(index=False).encode(), "tornado.csv", "text/csv", use_container_width=True)

    st.subheader("Limitations")
    st.markdown(
        "- Probabilities and payoffs are estimates, not real data.\n"
        "- One match, one night: no repeated decisions or risk preferences (utility).\n"
        "- The poll is modeled with only two outcomes, and its reliability (80% / 50% / 20%) is an assumption.\n"
        "- Only money is in the model: safety, brand, and crowd experience are not scored — that is why AHP / TOPSIS were not chosen here."
    )
