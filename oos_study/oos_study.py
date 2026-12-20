"""Routing requests to services, and handing the rest to a person: how well does confidence do it?

Data: CLINC150 (Larson et al., EMNLP 2019; CC BY 3.0), "plus" version: 150 in-scope intents across 10 domains
(banking, travel, utilities and others) and 1,200 out-of-scope training requests. A router should send in-scope
requests to the right intent and hand out-of-scope requests to a person instead of guessing.

Routers (TF-IDF word 1-2-grams + logistic regression):
  closed      trained on the 150 intents only; hands off when its top probability is below a threshold
  oos-class   trained with out-of-scope as a 151st class; hands off when it predicts that class or confidence is low
The threshold is chosen on the validation split for a target in-scope coverage (share of in-scope requests routed).
Test metrics: in-scope routing accuracy among routed requests, share of out-of-scope requests wrongly routed, and the
share of in-scope requests handed off, at coverage targets 80%, 90%, 95% and 99%.
"""

from __future__ import annotations

import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

TARGETS = (0.80, 0.90, 0.95, 0.99)


def load() -> dict:
    from datasets import load_dataset

    last = None
    for name in ("clinc/clinc_oos", "clinc_oos"):
        try:
            d = load_dataset(name, "plus")
            names = d["train"].features["intent"].names
            out = {}
            for k in d:
                df = d[k].to_pandas()
                out[k] = pd.DataFrame({"text": df["text"], "intent": [names[i] for i in df["intent"]]})
            return out
        except Exception as e:  # noqa: BLE001
            last = e
    raise SystemExit(f"CLINC150 not loaded: {last}")


def fit(train: pd.DataFrame, with_oos: bool):
    tr = train if with_oos else train[train.intent != "oos"]
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)
    X = vec.fit_transform(tr.text)
    m = LogisticRegression(max_iter=3000, C=20.0).fit(X, tr.intent)
    return vec, m


def scores(vec, m, df):
    P = m.predict_proba(vec.transform(df.text))
    cls = m.classes_
    top = P.argmax(1)
    pred = cls[top]
    conf = P[np.arange(len(P)), top]
    return pred, conf


def threshold_for(pred, conf, ins, target):
    """Highest threshold that still routes at least `target` of in-scope validation requests."""
    ok = np.sort(conf[ins & (pred != "oos")])[::-1]
    k = int(np.ceil(target * ins.sum()))
    return float(ok[k - 1]) if k <= len(ok) else 0.0


def evaluate(pred, conf, truth, thr):
    routed = (conf >= thr) & (pred != "oos")
    ins = truth != "oos"
    return {
        "threshold": float(thr),
        "in_scope_coverage": float(routed[ins].mean()),
        "routed_accuracy": float((pred[routed & ins] == truth[routed & ins]).mean())
        if (routed & ins).any()
        else float("nan"),
        "in_scope_wrongly_routed": float(((pred != truth) & routed & ins).sum() / ins.sum()),
        "oos_wrongly_routed": float(routed[~ins].mean()),
        "in_scope_handed_off": float((~routed)[ins].mean()),
    }


def run(splits: dict, out: str) -> dict:
    os.makedirs(out, exist_ok=True)
    tr, va, te = splits["train"], splits["validation"], splits["test"]
    res = {
        "train": int(len(tr)),
        "test": int(len(te)),
        "test_oos_share": float((te.intent == "oos").mean()),
        "results": {},
    }
    for name, w in (("closed", False), ("oos-class", True)):
        vec, m = fit(tr, w)
        pv, cv = scores(vec, m, va)
        pt, ct = scores(vec, m, te)
        ins_v = va.intent.to_numpy() != "oos"
        rows = []
        for t in TARGETS:
            rows.append(
                {"target_coverage": t, **evaluate(pt, ct, te.intent.to_numpy(), threshold_for(pv, cv, ins_v, t))}
            )
        rows.append({"target_coverage": "no threshold", **evaluate(pt, ct, te.intent.to_numpy(), 0.0)})
        res["results"][name] = rows
        for r in rows:
            print(
                name, r["target_coverage"], {k: round(v, 3) for k, v in r.items() if isinstance(v, float)}, flush=True
            )
    with open(os.path.join(out, "summary.json"), "w") as fh:
        json.dump(res, fh, indent=1)
    return res


def figure(res: dict, path: str):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7.5, 4.3))
    for name, col in (("closed", "#1f5fbf"), ("oos-class", "#d62728")):
        r = [x for x in res["results"][name] if x["target_coverage"] != "no threshold"]
        ax.plot(
            [x["in_scope_coverage"] for x in r],
            [x["oos_wrongly_routed"] for x in r],
            "o-",
            color=col,
            lw=2,
            label={"closed": "Trained on 150 intents only", "oos-class": "Trained with out-of-scope class"}[name],
        )
    ax.set_xlabel("In-scope requests routed automatically")
    ax.set_ylabel("Out-of-scope requests wrongly routed")
    ax.set_title("CLINC150: routing more requests lets more out-of-scope ones through")
    ax.set_ylim(0, 1)
    ax.grid(alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="oos_study/results")
    a = ap.parse_args()
    s = load()
    print({k: len(v) for k, v in s.items()}, flush=True)
    res = run(s, a.out)
    figure(res, os.path.join(a.out, "oos_routing.png"))


if __name__ == "__main__":
    main()
