# Experiment Copilot

Plan an A/B test, lock in how you will decide, and get a clear answer: **ship**, **don't ship** or **inconclusive**.

It is for product managers without a dedicated analyst. The examples come from seller support on an e-commerce platform, where teams test self-service tools and AI chat that help sellers solve problems without opening a case. All sample data is made up.

## Set it up

You need Python 3.9 or newer. In a terminal, go to this folder and run these once:

```bash
python3 -m venv .venv
```

```bash
.venv/bin/python -m pip install -r requirements.txt
```

These commands are for Mac and Linux. On Windows, use `.venv\Scripts\python` in place of `.venv/bin/python`.

## See the demo

```bash
.venv/bin/python demo.py
```

Open http://127.0.0.1:8001. Press Ctrl+C in the terminal to stop.

The demo keeps its data in `demo.db`, apart from your own plans. **It resets every time you start it**, so don't keep real work there.

### A 3-minute walkthrough

1. **The problem.** Teams often launch a test without agreeing how they will judge it, then argue about the results. Here the rule is saved before the test starts.
2. **Open "Guided fix for blocked listings".** Someone checked the results early. The lift is +3.00 points, which looks good, but the app says *Inconclusive* and warns that the test is not finished.
3. **Upload `samples/listing-fix-final.csv`** on that page. With enough sellers, the answer becomes *Ship*. The early look stays on record under "Earlier uploads".
4. **Open "AI chat assistant before the contact form".** The answer is *Don't ship*: more sellers opened a case, not fewer.
5. **Open "Payout status tracker".** There is *No decision*, because the groups are too uneven to trust.
6. **Click "Export for AI review".** This downloads a file you can give to any AI chat tool. The app itself never calls an AI, so there is no API cost.

| Sample plan | What it shows |
|---|---|
| Guided fix for blocked listings | Early look, then *Ship* after you upload the final file |
| AI chat assistant before the contact form | *Don't ship* |
| Suggest help articles while a seller writes a case | *Inconclusive*, even at full size |
| Payout status tracker in the seller dashboard | Uneven groups, so *No decision* |

## Use it for your own plans

```bash
.venv/bin/python -m uvicorn api:app
```

Open http://127.0.0.1:8000. Your plans are saved in `experiments.db` in this folder.

1. Click **New plan**, fill in the form and check the calculated sample size.
2. Save it before the test starts. Saved plans can't be edited.
3. When the test is over, upload a CSV with one row per group:

```csv
group,visitors,conversions
control,4300,1720
treatment,4300,1892
```

For seller support, `visitors` means sellers in the test and `conversions` means sellers who got the good outcome.

### Choosing a metric

The metric must be **one yes/no result per seller, where higher is better**.

- **Contact elimination:** count sellers who did *not* open a case within 7 days.
- **Self-service:** count sellers who solved the issue without opening a case.

If the metric has a waiting period such as 7 days, wait that long after the last seller joins before you count. The run time in the plan covers only the time for enough sellers to join.

## How it decides

1. If the groups are too uneven to be chance (chi-square p < 0.001), there is no decision.
2. **Ship** if the whole 95% confidence interval is above zero.
3. **Don't ship** if the whole interval is below zero, or below the smallest lift worth detecting.
4. Otherwise the result is **inconclusive**.

The rules are checked in that order, so a real gain that is smaller than your minimum still says *Ship*, with a note beside it. If the planned size was not reached, the app shows a warning but still gives a decision. Don't act on an early *Ship*.

## What it can't do yet

- **Handling time** or any other average. Only yes/no results work.
- **"Lower is better" metrics.** Flip them, as shown above.
- **Tests on support associates.** One associate handles many work articles, so the articles are not independent and the app would be too confident.
- **Check guardrails.** It reminds you of them, but you check them yourself.
- **Accounts or sharing.** There is no login, so run it only on your own computer and use made-up data.

## Run the tests

```bash
.venv/bin/python -m pytest
```

## What is in this folder

| File | Purpose |
|---|---|
| `stats.py` | All the statistics |
| `api.py` | Connects the screens, the statistics and the database |
| `db.py` | Saves plans and results |
| `export.py` | Writes the AI review files |
| `web/` | The screens, including copies of React (MIT license) and htm (Apache 2.0 license) |
| `demo.py`, `samples/` | The demo and its made-up data |
| `test_*.py` | Automated tests |
| `SPEC.md` | What version 1 does and does not include |
