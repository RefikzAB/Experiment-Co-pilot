"""HTTP API, and the web screens in web/. Takes and returns percentages; all statistics come from stats.py."""
import csv
import io
import pathlib
from typing import Annotated

from fastapi import FastAPI, HTTPException, Path, Response, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

import db
import export
from stats import ALPHA, POWER, analyze, days_needed, sample_size

MAX_COUNT = 10**12  # keeps numbers well inside what SQLite can store
MAX_CSV_BYTES = 100_000
WEB = pathlib.Path(__file__).with_name("web")
ALWAYS_CHECK = {"Cache-Control": "no-cache"}  # browsers must check for updated screens

app = FastAPI(title="Experiment Copilot")
RowId = Annotated[int, Path(ge=1, le=2**63 - 1)]


class PlanInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    idea: str = Field(min_length=1)
    hypothesis: str = Field(min_length=1)
    primary_metric: str = Field(min_length=1)
    guardrails: str = Field(min_length=1)
    baseline_pct: float = Field(gt=0, lt=100, description="10 means 10%")
    min_lift_pp: float = Field(ge=0.01, lt=100, description="2 means 2 percentage points")
    daily_visitors: int = Field(ge=1, le=MAX_COUNT)


def decision_rule(min_lift_pp):
    """The rule in words, in the order stats.analyze applies it."""
    return (
        f"Two-sided test, 50/50 split, significance {ALPHA}, power {POWER}. "
        "If the traffic split is uneven (chi-square p < 0.001): no decision. "
        f"Otherwise use the {1 - ALPHA:.0%} confidence interval for the lift, checking in this order. "
        "1) Ship if it is entirely above zero. "
        f"2) Don't ship if it is entirely below zero or entirely below {min_lift_pp:g} percentage points. "
        "3) Otherwise inconclusive.")


def parse_csv(raw):
    """Return {"control": (visitors, conversions), "treatment": (...)} or raise ValueError."""
    if len(raw) > MAX_CSV_BYTES:
        raise ValueError("The file is too large. It should have one row per group.")
    try:
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True))
    except (UnicodeDecodeError, csv.Error):
        raise ValueError("The file is not a readable CSV.")
    rows = [[cell.strip() for cell in row] for row in rows if any(cell.strip() for cell in row)]
    if not rows or sorted(rows[0]) != ["conversions", "group", "visitors"]:
        raise ValueError("The CSV columns must be: group, visitors, conversions")

    groups = {}
    for cells in rows[1:]:
        if len(cells) != 3:
            raise ValueError("Every CSV row must have exactly 3 values.")
        row = dict(zip(rows[0], cells))
        name = row["group"].lower()
        if name not in ("control", "treatment"):
            raise ValueError("Groups must be named control and treatment.")
        if name in groups:
            raise ValueError(f"The {name} group appears more than once. Use one row per group.")
        counts = []
        for column in ("visitors", "conversions"):
            text = row[column]
            if not (text.isascii() and text.isdigit() and len(text) <= 13 and int(text) <= MAX_COUNT):
                raise ValueError(f"{column} for {name} must be a whole number, without commas or signs.")
            counts.append(int(text))
        groups[name] = tuple(counts)
    if len(groups) != 2:
        raise ValueError("The CSV needs one control row and one treatment row.")
    return groups


def plan_or_404(conn, plan_id):
    plan = db.get_plan(conn, plan_id)
    if plan is None:
        raise HTTPException(404, "Plan not found")
    return plan


def calculate(plan):
    """Everything about a plan that is worked out rather than typed in."""
    try:
        per_group = sample_size(plan.baseline_pct / 100, plan.min_lift_pp / 100)
    except ValueError:
        raise HTTPException(422, "Baseline plus smallest lift must be below 100%.")
    return {
        **plan.model_dump(),
        "sample_size_per_group": per_group,
        "days_needed": days_needed(per_group, plan.daily_visitors),
        "decision_rule": decision_rule(plan.min_lift_pp),
    }


@app.post("/plans/preview")
def preview_plan(plan: PlanInput):
    """Calculate a plan without saving it, so it can be checked first."""
    return calculate(plan)


@app.post("/plans", status_code=201)
def create_plan(plan: PlanInput):
    values = calculate(plan)
    with db.connect() as conn:
        return db.insert(conn, "plans", values)


@app.get("/plans")
def read_plans():
    with db.connect() as conn:
        return db.list_plans(conn)


@app.get("/plans/{plan_id}")
def read_plan(plan_id: RowId):
    with db.connect() as conn:
        return plan_or_404(conn, plan_id)


@app.post("/plans/{plan_id}/results", status_code=201)
def create_result(file: UploadFile, plan_id: RowId):
    with db.connect() as conn:
        plan = plan_or_404(conn, plan_id)
        try:
            groups = parse_csv(file.file.read(MAX_CSV_BYTES + 1))
            control, treatment = groups["control"], groups["treatment"]
            result = analyze(*control, *treatment,
                             plan["min_lift_pp"] / 100, plan["sample_size_per_group"])
        except ValueError as error:
            raise HTTPException(422, str(error))
        # With an uneven split, stats.py gives only a warning, so the numbers stay empty.
        low, high = result.get("ci", (None, None))
        in_points = lambda value: None if value is None else value * 100
        return db.insert(conn, "results", {
            "plan_id": plan_id,
            "control_visitors": control[0], "control_conversions": control[1],
            "treatment_visitors": treatment[0], "treatment_conversions": treatment[1],
            "decision": result["decision"],
            "lift_pp": in_points(result.get("lift")),
            "ci_low_pp": in_points(low), "ci_high_pp": in_points(high),
            "p_value": result.get("p_value"),
            "warning": result["warning"],
        })


@app.get("/plans/{plan_id}/results")
def read_results(plan_id: RowId):
    with db.connect() as conn:
        plan_or_404(conn, plan_id)
        return db.list_results(conn, plan_id)


def markdown_file(text, name):
    return Response(text, media_type="text/markdown",
                    headers={"Content-Disposition": f'attachment; filename="{name}"', **ALWAYS_CHECK})


@app.get("/plans/{plan_id}/export")
def export_plan(plan_id: RowId):
    with db.connect() as conn:
        plan = plan_or_404(conn, plan_id)
    return markdown_file(export.plan_markdown(plan), f"plan-{plan_id}-for-ai-review.md")


@app.get("/plans/{plan_id}/results/{result_id}/export")
def export_result(plan_id: RowId, result_id: RowId):
    with db.connect() as conn:
        plan = plan_or_404(conn, plan_id)
        result = db.get_result(conn, plan_id, result_id)
    if result is None:
        raise HTTPException(404, "Result not found")
    return markdown_file(export.result_markdown(plan, result),
                         f"plan-{plan_id}-result-{result_id}-for-ai-review.md")


class Screens(StaticFiles):
    def file_response(self, *args, **kwargs):
        response = super().file_response(*args, **kwargs)
        response.headers.update(ALWAYS_CHECK)
        return response


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(WEB / "index.html", headers=ALWAYS_CHECK)


app.mount("/static", Screens(directory=WEB), name="static")
