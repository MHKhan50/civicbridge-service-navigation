"""One front door for both projects: a message is either a question about help (benefits, support) or a report
about a service (a broken street light, a missed bin). Questions go to the CivicBridge screening; reports go to the
service-routing project (`civicbridge route`, installed in its own environment, command in ROUTING_CMD), which
files them with a reference and department. A message can be both, and then both run."""

from __future__ import annotations

import json
import os
import subprocess
from typing import Dict, List, Optional

REPORT = ("broken", "not working", "missed", "leak", "pothole", "rubbish", "bin ", "bins", "street light",
          "streetlight", "flytip", "fly-tip", "graffiti", "blocked drain", "kharab", "toot", "kachra", "gutter",
          "shikayat", "complaint")
HELP = ("benefit", "universal credit", "pension", "help with", "entitled", "support", "madad", "imdad", "bisp",
        "council tax", "child payment", "low income", "can i get", "kya mil")


def kind(text: str) -> List[str]:
    t = f" {text.lower()} "
    out = [k for k, words in (("report", REPORT), ("help", HELP)) if any(w in t for w in words)]
    return out or ["help"]


def route(text: str, cmd: Optional[str] = None, out: str = "routed", timeout: int = 60) -> Optional[List[Dict]]:
    exe = (cmd or os.environ.get("ROUTING_CMD", "")).split()
    if not exe:
        return None
    try:
        r = subprocess.run([*exe, "route", text, "--json", "--out", out], capture_output=True, text=True,
                           timeout=timeout, check=False)
        return json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else None
    except (OSError, subprocess.TimeoutExpired, ValueError, IndexError):
        return None
