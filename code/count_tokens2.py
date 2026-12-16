import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import claude_batch2 as cb

system = (cb.ROOT / "prompt" / "prompt_system.txt").read_text()
rows = [json.loads(l) for l in (cb.UPLOAD / "claude_dev.jsonl").open(encoding="utf-8")][:20]
for model in ("claude-sonnet-5-5", "claude-opus-5-5"):
    s, b = cb.call("POST", "/v1/messages/count_tokens", {"model": model, "system": system, "messages": [{"role": "user", "content": "x"}]})
    sys_tokens = b.get("input_tokens") if s == 200 else b
    tot = 0
    for r in rows:
        s2, b2 = cb.call("POST", "/v1/messages/count_tokens", {"model": model, "system": system, "messages": [{"role": "user", "content": r["narrative"]}]})
        tot += b2.get("input_tokens", 0) if s2 == 200 else 0
    print(model, "system+x tokens", sys_tokens, "mean full input over 20 DEV rows", round(tot / len(rows), 1))
