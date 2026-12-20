import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "oos_study"))
import oos_study as oo  # noqa: E402


def _fake(n, seed):
    rng = np.random.default_rng(seed)
    words = {"balance": "what is my bank balance", "weather": "will it rain today", "bill": "pay my electricity bill"}
    rows = []
    for _ in range(n):
        k = rng.choice(list(words) + ["oos"], p=[0.3, 0.3, 0.3, 0.1])
        txt = words[k] + " please" if k != "oos" else rng.choice(["tell me a joke", "who won the match", "sing a song"])
        rows.append({"text": txt, "intent": k})
    return pd.DataFrame(rows)


def test_threshold_for():
    pred = np.array(["a", "a", "b", "oos"])
    conf = np.array([0.9, 0.5, 0.7, 0.99])
    ins = np.array([1, 1, 1, 0], bool)
    assert oo.threshold_for(pred, conf, ins, 2 / 3) == 0.7


def test_run(tmp_path):
    res = oo.run({"train": _fake(300, 0), "validation": _fake(100, 1), "test": _fake(200, 2)}, str(tmp_path))
    r = res["results"]["oos-class"][-1]
    assert r["routed_accuracy"] > 0.9 and r["oos_wrongly_routed"] < 0.2
    assert res["results"]["closed"][-1]["oos_wrongly_routed"] > 0.8
    oo.figure(res, str(tmp_path / "f.png"))
