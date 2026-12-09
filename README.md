# 🚀 Koshary Rocket DSS — Final package (DSS Project 2026–2027)

One food truck, one match night, one decision: where should the truck go,
and is the fan-pulse poll worth buying first?

## Files in this folder

| File | What it is |
|---|---|
| `app.py` | Streamlit app — 4 tabs: A. Problem Definition, B. Data Input, C. Apply Decision Techniques, D. Results & Recommendation |
| `decision_logic.py` | All calculations, no UI: Decision Analysis, Decision Tree + Bayes, Hurwicz, Tornado, sensitivity, payoff breakdown |
| `test_decision_logic.py` | Locked-in tests: EMV 67.5, EVPI 28.75, EVSI 10.85, net with poll 70.35 |
| `requirements.txt` | streamlit, pandas, numpy>=2.0, graphviz |
| `NUMBERS_STORY.md` | Where the numbers came from: Customers × Avg bill × 40% margin − Fixed cost − Waste |
| `DEMO_SCRIPT.md` | 3-minute demo script + answers to expected doctor questions |
| `INSTALL_WINDOWS.md` | Windows install + run + Streamlit Cloud backup |
| `install.bat` | Double-click on Windows: installs, tests, starts the app |
| `DSS_Project_Explanation.pdf` | Arabic explanation + manual calculations + Q&A for the team |
| `DSS_Project__1.pdf` | Original project brief |

## The decision (default numbers, thousand EGP)

- **Decision Analysis:** Maximax → Downtown, Maximin → Delivery, Minimax Regret → Stadium, **EMV → Downtown 67.5**. EVPI 28.75.
- **Decision Tree:** P(Optimistic poll) 0.56. **Buy the poll (cost 8, EVSI 10.85).** Optimistic → Downtown (104.46), Pessimistic → Delivery (45.11). Expected profit **70.35** vs 67.5 without the poll.
- **Sensitivity:** Downtown stays the EMV winner while P(Egypt Wins) ≥ 0.30. Tornado top cell: Downtown — Egypt Wins (±20% moves EMV by 27k).
- **Risk:** Hurwicz α slider (0 = Maximin, 1 = Maximax) + maximum-acceptable-loss filter — e.g. a 30k loss limit removes Downtown only.

## Run it
```
pip install -r requirements.txt
python test_decision_logic.py
python -m streamlit run app.py
```
Or on Windows, double-click `install.bat`.

## Still to do before submission
- [x] PowerPoint, 10 sections, with the same numbers as the app (see brief §05) — `Koshary_Rocket_DSS_Presentation.pptx`, 13 slides
- [x] Deploy a backup copy on Streamlit Cloud and test the link from a phone — https://koshary-rocket-sz2pywc2hbjrhrcj5jgx23.streamlit.app/
- [ ] Rehearse the demo once with the DEMO_SCRIPT, resetting probabilities to 0.45 / 0.30 / 0.25 and poll cost to 8 afterwards
