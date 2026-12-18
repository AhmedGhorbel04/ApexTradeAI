"""Explicit local-only research. No authority over models, files or execution."""
import json
import re
import time
import tomllib
from collections import Counter

import requests

from .archive import digest
from .storage import publish

LABELS = ("insufficient_evidence", "review_costs", "review_drift", "review_data")
PROMPT = "Classify a research limitation. Reply only with a JSON object with one key concern from " + str(LABELS)


def parse(data):
    if not isinstance(data,dict) or set(data) != {"concern"} or data["concern"] not in LABELS:
        raise ValueError("Invalid council response")
    return data["concern"]


class Local:
    def query(self, model, facts):
        if not re.fullmatch(r"[a-zA-Z0-9_.:-]{1,64}",model) or "cloud" in model.lower():
            raise ValueError("Invalid offline model name")
        body = dict(model=model,stream=False,temperature=0,max_tokens=48,
                    messages=[dict(role="system",content=PROMPT),
                              dict(role="user",content=json.dumps(facts))])
        with requests.Session() as client:
            client.trust_env = False
            with client.post("http://127.0.0.1:11434/v1/chat/completions",json=body,
                             stream=True,timeout=(1,6),allow_redirects=False) as r:
                if r.status_code != 200:
                    raise ValueError("Provider unavailable")
                raw = r.raw.read(8193,decode_content=True)
                if len(raw)>8192:
                    raise ValueError("Oversized response")
        return json.loads(json.loads(raw)["choices"][0]["message"]["content"])


def review(storage, provider=None):
    with storage.lock("council"):
        return _review(storage,provider)


def _review(storage,provider):
    from .continuity import valid_path
    cfg = tomllib.loads((storage.root / "configs/council.toml").read_text())
    if cfg["enabled"] is not True:
        return dict(status="disabled",concern=LABELS[0])
    if not 1 <= len(cfg["models"]) <= 2 or len(set(cfg["models"]))!=len(cfg["models"]):
        raise ValueError("One or two independent local models required")
    storage.admit()
    provider = provider or Local()
    # Only bounded aggregate counts. No file contents, paths, P&L or untrusted news.
    summary = json.loads((storage.data / "study-B.json").read_text())
    facts = {key:summary[key] for key in ("tests","significant")}
    if any(type(x) is not int or not 0<=x<=100 for x in facts.values()):
        raise ValueError("Invalid research data")
    path = valid_path(storage.data / "council.json")
    cooldown = valid_path(storage.data / "council-retry.json")
    cache = json.loads(path.read_text()) if path.exists() else {}
    now = int(time.time())
    until = json.loads(cooldown.read_text()) if cooldown.exists() else 0
    if type(until) is not int or until<0:
        raise ValueError("Invalid advisory cooldown")
    reserved = False
    votes = []
    records = {}
    for model in cfg["models"]:
        key = digest([model, facts, PROMPT])
        prior = cache.get(key,{})
        if 0 <= now-prior.get("time",0)<(3600 if "vote" in prior else 300):
            record = prior
        else:
            if now<until:
                return dict(status="abstain",valid=0,concern=LABELS[0],throttled=True)
            if not reserved:
                # Reserve one batch of at most two local queries, even across crashes.
                publish(cooldown,json.dumps(now+300).encode())
                reserved = True
            try:
                record = dict(time=now,vote=parse(provider.query(model,facts)))
            except Exception as e:
                record = dict(time=now,failure=type(e).__name__)
        records[key] = record
        if record.get("vote") in LABELS:
            votes.append(record["vote"])
    publish(path,json.dumps(records).encode())
    agreed = len(votes)==len(cfg["models"]) and len(Counter(votes))==1
    return dict(status="advisory" if agreed else "abstain",valid=len(votes),
                concern=votes[0] if agreed else LABELS[0])
