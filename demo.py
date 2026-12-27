"""Starts the app with made-up seller support data, in its own database.

Every start rebuilds demo.db from the samples folder. experiments.db is never touched.
"""
import io
import json
import os
from pathlib import Path

import uvicorn
from fastapi import UploadFile

import api

HERE = Path(__file__).parent
SAMPLES = HERE / "samples"
DEMO_DB = HERE / "demo.db"
PORT = 8001


def load_samples():
    """Save each sample plan and its results through the same code the app uses."""
    for sample in json.loads((SAMPLES / "plans.json").read_text(encoding="utf-8")):
        plan = api.create_plan(api.PlanInput(**sample["plan"]))
        for name in sample["results"]:
            api.create_result(UploadFile(io.BytesIO((SAMPLES / name).read_bytes())), plan["id"])


if __name__ == "__main__":
    DEMO_DB.unlink(missing_ok=True)
    os.environ["EXPERIMENT_DB"] = str(DEMO_DB)
    load_samples()
    print(f"\nDemo ready: open http://127.0.0.1:{PORT}  (press Ctrl+C here to stop)\n")
    uvicorn.run(api.app, host="127.0.0.1", port=PORT, log_level="warning")
