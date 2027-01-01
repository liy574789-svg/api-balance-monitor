#!/usr/bin/env python3
"""Check API balances for multiple providers and write a snapshot.

Checks (all read-only):
- DeepSeek: GET https://api.deepseek.com/user/balance (via balance.py helper)
- Kimi:     GET https://api.moonshot.cn/v1/users/me/balance (via balance.py helper)
- Qwen:     `bl benefit free-tier` (Bailian CLI, OAuth login on this machine)
- OpenAI:   GET /dashboard/billing/credit_grants (expected 403 for an API key;
            balance is console-only, known $0 until topped up)

Writes balances.json and prints one line per provider plus ALERT lines for
balances below threshold. Thresholds are in THRESHOLDS.
No credential appears in this file, in arguments, or in logs.

Adaptation notes (read SKILL.md first):
- Paths come from env vars: MUSE_HOME (default /home/hatch) and
  API_BALANCE_OUT (default $MUSE_HOME/workspace/api-balance/balances.json).
- The DeepSeek/Kimi checks call Muse connector helpers
  (custom.deepseek / custom.kimi bin/balance.py) which read the API key
  from Muse's secure credential store via a surrogate token. If you are
  not running inside Muse, replace those two calls with direct HTTP
  requests using your own key, e.g. curl with Authorization: Bearer $KEY.
- The Qwen check needs the Bailian CLI (`npm install -g bailian-cli`)
  logged in via `bl auth login --oauth`.
"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

HOME = os.environ.get("MUSE_HOME", "/home/hatch")
OUT = os.environ.get(
    "API_BALANCE_OUT", f"{HOME}/workspace/api-balance/balances.json"
)

THRESHOLDS = {
    "deepseek": {"warn_below_cny": 5.0, "urgent_below_cny": 2.0},
    "kimi": {"warn_below_cny": 10.0, "urgent_below_cny": 5.0},
    "qwen": {"warn_below_tokens": 100000, "urgent_below_tokens": 20000},
}

TOPUP = {
    "deepseek": "https://platform.deepseek.com/top_up",
    "kimi": "https://platform.moonshot.cn/console/account",
    "qwen": "https://bailian.console.aliyun.com/cn-beijing/?tab=app#/api-key",
    "openai": "https://platform.openai.com/settings/organization/billing",
    "grok": "https://console.x.ai/team/default/billing",
    "doubao": "https://console.volcengine.com/ark/region:ark+cn-beijing/apiKey",
    "gemini": "https://aistudio.google.com/",
    "claude": "https://console.anthropic.com/settings/billing",
}


def run(cmd, timeout=90):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return -1, str(e)


def check_deepseek():
    code, out = run(["python3", f"{HOME}/workspace/custom-connectors/custom.deepseek/bin/balance.py"])
    m = re.search(r"\{.*\}", out, re.S)
    if code != 0 or not m:
        return {"status": "check_failed", "detail": out.strip()[-200:]}
    d = json.loads(m.group(0))
    cny = next((b for b in d.get("balance_infos", []) if b.get("currency") == "CNY"), {})
    total = float(cny.get("total_balance") or 0)
    t = THRESHOLDS["deepseek"]
    status = "ok"
    if total < t["urgent_below_cny"]:
        status = "urgent"
    elif total < t["warn_below_cny"]:
        status = "low"
    return {"status": status, "balance_cny": total, "available": d.get("is_available"),
            "topup": TOPUP["deepseek"]}


def check_kimi():
    code, out = run(["python3", f"{HOME}/workspace/custom-connectors/custom.kimi/bin/balance.py"])
    m = re.search(r"\{.*\}", out, re.S)
    if code != 0 or not m:
        return {"status": "check_failed", "detail": out.strip()[-200:]}
    d = json.loads(m.group(0)).get("data", {})
    total = float(d.get("available_balance") or 0)
    t = THRESHOLDS["kimi"]
    status = "ok"
    if total < t["urgent_below_cny"]:
        status = "urgent"
    elif total < t["warn_below_cny"]:
        status = "low"
    return {"status": status, "balance_cny": total,
            "voucher_cny": float(d.get("voucher_balance") or 0),
            "cash_cny": float(d.get("cash_balance") or 0),
            "topup": TOPUP["kimi"]}


def check_qwen():
    # Prefer a persistent bl install (e.g. ~/.npm-global/bin/bl): a global
    # npm install outside $HOME can vanish when the machine is rebuilt,
    # while the Bailian OAuth login in ~/.bailian survives. Fall back to
    # whatever `bl` is on PATH.
    home_bl = os.path.expanduser("~/.npm-global/bin/bl")
    bl_cmd = home_bl if os.path.exists(home_bl) else "bl"
    code, out = run([bl_cmd, "benefit", "free-tier", "--output", "json"])
    m = re.search(r"\{.*\}", out, re.S)
    data = None
    if m:
        try:
            data = json.loads(m.group(0))
        except json.JSONDecodeError:
            data = None
    remaining = None
    expires = None
    if isinstance(data, dict):
        items = data.get("items") or data.get("models") or []
        for it in items:
            if it.get("model") == "qwen4-max":
                remaining = it.get("remaining") or it.get("remainingTokens")
                expires = it.get("expires") or it.get("expireAt")
                break
    if remaining is None:
        # Fall back to the text layout: "qwen4-max · Text\nRemaining  999,584 / 1,000,000"
        mm = re.search(r"qwen4-max.*?Remaining\s+([\d,]+)\s*/\s*([\d,]+)", out, re.S)
        if mm:
            remaining = int(mm.group(1).replace(",", ""))
        em = re.search(r"qwen4-max.*?Expires\s+(\S+)", out, re.S)
        if em:
            expires = em.group(1)
    if remaining is None:
        return {"status": "check_failed", "detail": out.strip()[-200:]}
    t = THRESHOLDS["qwen"]
    status = "ok"
    if remaining < t["urgent_below_tokens"]:
        status = "urgent"
    elif remaining < t["warn_below_tokens"]:
        status = "low"
    return {"status": status, "remaining_tokens": int(remaining),
            "total_tokens": 1000000, "expires": expires, "topup": TOPUP["qwen"]}


def main():
    checked_at = datetime.now(timezone.utc).isoformat()
    providers = {
        "deepseek": check_deepseek(),
        "kimi": check_kimi(),
        "qwen": check_qwen(),
        # No API balance for these; console only.
        "openai": {"status": "empty", "balance_usd": 0.0,
                   "note": "API key has no balance endpoint (403); top up in console",
                   "topup": TOPUP["openai"]},
        "grok": {"status": "console_only",
                 "note": "No public balance API; check console billing",
                 "topup": TOPUP["grok"]},
        "doubao": {"status": "console_only",
                   "note": "500K free tokens per model; balance in Ark console",
                   "topup": TOPUP["doubao"]},
        "gemini": {"status": "free_tier",
                   "note": "Google free tier, no balance; daily request limits",
                   "topup": TOPUP["gemini"]},
        "claude": {"status": "not_connected",
                   "note": "Not connected; $5 minimum top-up",
                   "topup": TOPUP["claude"]},
    }
    snapshot = {"checked_at": checked_at, "providers": providers}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)
    alerts = []
    for name, p in providers.items():
        print(f"{name}: {p.get('status')} {json.dumps(p, ensure_ascii=False)}")
        if p.get("status") in ("low", "urgent", "empty"):
            alerts.append(f"ALERT {name}: {p.get('status')} — top up: {p.get('topup')}")
    for a in alerts:
        print(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
