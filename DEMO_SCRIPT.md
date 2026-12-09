# Koshary Rocket DSS — Demo script (3 minutes, for the doctor)

Run it first, before the presentation:
```
pip install -r requirements.txt
python test_decision_logic.py
streamlit run app.py
```
If the browser does not open alone, go to http://localhost:8501
**Backup for presentation day:** also deploy the same folder on Streamlit Cloud
and keep that link ready. Do not rely on localhost alone.

## 0:00 — The hook (Tab A, 20 sec)
"Koshary Rocket is a food truck in Cairo. Egypt plays tonight, the truck can
only be in one place. Where should it go — and is it worth paying 8,000 EGP
for a fan-pulse poll before deciding?"
Point at the 4 alternatives and the 3 states. Do not read the whole tab.

## 0:20 — Show it is dynamic, not a screenshot (Tab B, 40 sec)
1. Change the probabilities **together** to P(Win) 0.20 / Draw 0.40 / Lose 0.40
   — say: "watch Tab D, the winner flips to Delivery." Change them back to
   0.45 / 0.30 / 0.25. (Do NOT change only P(Win) to 0.20 and leave the rest —
   the app would normalise all three and the demo gets messy.)
2. Change the poll cost from 8 to 15 — say: "EVSI is 10.85, so at 15 the
   poll is no longer worth it — the app itself says Skip."
   Change it back to 8.
3. Deliberately make the probabilities sum to 1.20 — say: "the app does
   not crash, it warns me and normalises proportionally." Fix them back.
This one minute is what earns the 3 dynamic-code marks.

## 1:00 — The two techniques (Tab C, 60 sec)
- Decision Analysis: "The four criteria disagree on purpose. Maximax says
  Downtown, Maximin says Delivery, Minimax Regret says the Stadium, EMV
  says Downtown with 67.5. The answer depends on attitude to risk."
- Show the regret table and the EVPI: "Perfect information would be worth
  28.75 at most — so no real poll can ever be worth more than that."
- Decision Tree: "Now the sequential question. Bayes updates the
  probabilities: after an Optimistic poll, P(Win) becomes 64%. After a
  Pessimistic poll, it becomes 20%. So the plan is: Optimistic → Downtown,
  Pessimistic → Delivery. EVSI is 10.85, cost is 8, so we buy."
- Risk (new): move the Hurwicz α slider to 0, then to 1 — "at 0 we are
  Maximin and Delivery wins, at 1 we are Maximax and Downtown wins. The
  slider is the owner's risk attitude, stated out loud." Then set the
  maximum acceptable loss to 30 — "Downtown disappears, because it can
  lose 60 in one night. That is Risk as a rule, not a feeling."

## 2:00 — The recommendation + sensitivity (Tab D, 60 sec)
- "Recommendation: buy the poll, expected profit 70.35 instead of 67.5."
- Then the line that impresses a doctor — point at the sensitivity chart:
  "But look how fragile it is. The poll is only just worth it — the margin
  is 2.85. And Downtown only stays the EMV winner while P(Win) is 30% or
  higher. Below 30%, Delivery wins. That is the sensitivity analysis."
- Tornado (new): "And if one number is wrong, which one hurts most?
  Move Downtown-on-a-Win by ±20% and the EMV moves by 27k — more than any
  other cell. That is the number we double-checked first."
- Finish with the risk note: "If the owner cannot afford a bad night, he
  may still prefer Delivery — the safest choice — even though its EMV is lower."
- Click "Download CSV" once, to show the numbers in the app and the
  presentation are the same file.

## If the doctor asks…
- "Where is the cost?" → Tab B, revenue − cost breakdown. Example:
  Downtown on a win: revenue 180 − fixed cost 30 = net payoff 150.
- "Why not AHP / TOPSIS?" → "They are multi-criteria. Here the objective
  is one number — expected net profit — and the real question is sequential:
  buy information first or not. That is exactly Decision Analysis + Tree."
- "Are these real data?" → "No — estimates, and here is the method:
  Customers × Avg bill × 40% margin − Fixed cost − Waste. Stadium on a Win:
  2,400 customers × 120 EGP × 40% − 25k ≈ 90k. The full table is in Tab A
  and in NUMBERS_STORY.md. Change any input and the answer updates."
- "What if Graphviz fails?" → The tree has a text fallback; the strategy
  is still shown in words, nothing goes blank.

## Checklist before you present
- [ ] Fresh install in a clean folder: pip install -r requirements.txt
- [ ] App opens, all 4 tabs work, tree is visible
- [ ] Probabilities reset to 0.45 / 0.30 / 0.25, poll cost back to 8
- [ ] Presentation uses the same numbers: EMV 67.5, EVPI 28.75, EVSI 10.85, net 70.35
