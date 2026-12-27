from fastapi.testclient import TestClient

import demo
from api import app


def test_samples_show_every_kind_of_outcome(tmp_path, monkeypatch):
    monkeypatch.setenv("EXPERIMENT_DB", str(tmp_path / "test.db"))
    demo.load_samples()
    client = TestClient(app)
    plans = {plan["idea"].split()[0]: plan for plan in client.get("/plans").json()}

    def latest(name):
        return client.get(f"/plans/{plans[name]['id']}/results").json()[0]

    assert latest("Payout")["decision"] is None and "Uneven" in latest("Payout")["warning"]
    assert latest("Suggest")["decision"] == "inconclusive" and latest("Suggest")["warning"] is None
    assert latest("AI")["decision"] == "don't ship" and latest("AI")["warning"] is None
    assert latest("Guided")["decision"] == "inconclusive" and "early look" in latest("Guided")["warning"]

    # The live step in the README demo: upload the final file to the first plan listed.
    first = client.get("/plans").json()[0]
    assert first == plans["Guided"]
    content = (demo.SAMPLES / "listing-fix-final.csv").read_bytes()
    final = client.post(f"/plans/{first['id']}/results", files={"file": ("f.csv", content)}).json()
    assert final["decision"] == "ship" and final["warning"] is None
    assert final["ci_low_pp"] > 0 and final["lift_pp"] > first["min_lift_pp"]
