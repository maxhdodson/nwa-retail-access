"""Store-load sensitivity (congestion-adjusted Huff): closed model, convergence, gamma 0 is today's model."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
S = json.loads((ROOT / "outputs" / "summary.json").read_text())
SL = S["store_load"]


def test_closed_model_at_every_gamma():
    for g, r in SL["runs"].items():
        assert r["assigned_total"] == r["demand_total"], g


def test_every_gamma_converges():
    for g, r in SL["runs"].items():
        assert r["converged"] and r["iterations"] < 1000, g


def test_gamma_zero_is_todays_model():
    r0 = SL["runs"]["0"]
    assert r0["sites_kept"] == len(S["market"]["sites"]) and r0["dropped"] == [] and r0["new_sites"] == []
    assert r0["order"] == sorted(r0["order"])
    assert r0["attract_min_max"] == [0.5, 2.0]
    assert SL["main_gamma"] == 0.0


def test_congested_unit():
    """A toy market: gamma 0 leaves attractiveness alone; gamma 1 moves pull from the crowded store and
    still assigns every dollar."""
    import store_load
    d = np.array([[1.0, 3.0], [1.0, 3.0], [2.0, 1.0]])
    spend = np.array([100.0, 100.0, 100.0])
    a0 = np.array([1.0, 1.0])
    sq = np.array([10.0, 10.0])
    z = store_load.congested(a0, d, spend, sq, 1.5, 0.0)
    assert np.allclose(z["attract"], a0)
    c = store_load.congested(a0, d, spend, sq, 1.5, 1.0)
    assert c["converged"] and abs(c["assigned"].sum() - 300) < 1e-6
    assert c["assigned"][0] < z["assigned"][0]


def test_load_words():
    """Research: 'high modelled spending per square foot', never busy or crowded, and no money claims."""
    text = json.dumps(SL).lower()
    for bad in ("busy", "crowded", "sales", "revenue", "profit"):
        assert bad not in text.replace("real crowding", ""), bad


def test_penalty_only():
    """Research (after QA pass 91): no store gains pull; only stores above the median load lose some."""
    for g, r in SL["runs"].items():
        assert r["factor_min_max"][1] <= 1.0 + 1e-9, g
        assert r["attract_min_max"][1] <= 2.0 + 1e-9, g
    import store_load
    d = np.array([[1.0, 3.0], [1.0, 3.0], [2.0, 1.0]])
    c = store_load.congested(np.array([1.0, 1.0]), d, np.array([100.0] * 3), np.array([10.0, 10.0]), 1.5, 1.0)
    assert (c["attract"] <= 1.0 + 1e-12).all()
