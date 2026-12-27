# Experiment Copilot: Version 1 Spec

## User
A PM or founder who runs A/B tests without a dedicated analyst.

## Problem (a hypothesis to check with 5 people)
Tests launch with vague success metrics and no decision rule, so results get argued about or misread.

## What version 1 does
1. **Plan:** enter an idea, hypothesis, primary metric, guardrails, baseline conversion rate, smallest lift worth detecting (in percentage points) and daily eligible visitors.
2. **Get a plan:** what the user typed, plus the calculated sample size per group and estimated run time.
3. **Save** the plan and decision rule before the test starts.
4. **Analyze:** upload a CSV with columns `group, visitors, conversions` (groups: control, treatment).
5. **Decide:** traffic split check, lift, confidence interval, p-value and a ship / don't ship / inconclusive result.
6. **Export for AI review:** a button on the plan and results screens downloads a Markdown file the user can take to any AI tool. It contains the plan or results, plus instructions telling the AI not to change any numbers or the decision.

## Rules
- Code does all math and makes the decision. The app makes no AI calls.
- The user writes the hypothesis, primary metric and guardrails.
- Defaults: 50/50 split, two-sided test, significance 0.05, power 0.80.
- Flag an uneven split (sample ratio mismatch, chi-square p < 0.001) and give no recommendation.
- Ship: the interval is entirely above zero. Don't ship: entirely below zero, or entirely below the smallest lift worth detecting. Otherwise: inconclusive.
- Warn if results are analyzed before the planned sample size is reached.
- Use made-up data only.

## Not in version 1
AI API calls, accounts, integrations, more than two groups, revenue or time metrics.

## Stack
React front end, Python (FastAPI, SciPy, statsmodels) back end, SQLite. No LLM API in version 1.

## Build order
1. Sample size and analysis functions, with tests
2. API and database
3. Screens for plan and results
4. Export for AI review (Markdown download)
5. Sample data, README and demo

## Later phase
Connect an LLM API to draft hypotheses, metrics and guardrails and to explain results inside the app. Code still does all math and makes the decision. API keys stay in a `.env` file that Git ignores.

## Success measure
5 people complete a plan without help, and at least 3 say they would use it again.
