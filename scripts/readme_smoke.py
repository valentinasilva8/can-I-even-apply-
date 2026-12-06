#!/usr/bin/env python3
"""Run the three README tasks against a live deployment.

Uses the same endpoints as the page: GET /samples/{name}, POST /check
(Accept: text/event-stream, the same header page.js sends), then POST /ask.
Prints pass or fail per line. A timeout or a 5xx is retried once.
"""
import json
import sys
import time
import urllib.error
import urllib.request

DEFAULT_BASE = "https://can-i-apply-jq4klbcf7q-ue.a.run.app"
CITIZENSHIP = (
    "Must be a U.S. citizen with the ability to obtain and maintain "
    "a U.S. Government security clearance"
)
ASKS = (
    ("compare", "How does Grainger compare with other companies hiring data roles in Illinois?", 90),
    ("count", "How many entry-level H-1Bs did Grainger file each year?", 90),
    ("rules", "If my H-1B is selected while I'm on OPT, can I keep working after my OPT ends?", 90),
)


def _line(ok, text):
    print(("PASS " if ok else "FAIL ") + text, flush=True)
    return ok


def _call(method, url, payload, timeout, accept):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Accept": accept}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            return resp.status, body, time.perf_counter() - started, None
    except urllib.error.HTTPError as exc:
        body = exc.read()
        return exc.code, body, time.perf_counter() - started, None
    except Exception as exc:
        return None, b"", time.perf_counter() - started, exc


def request_json(method, path, base, payload=None, timeout=180, accept="application/json"):
    """One HTTP call, retried once on timeout, connection error, or HTTP 5xx."""
    url = base.rstrip("/") + path
    notes = []
    for attempt in (1, 2):
        status, body, elapsed, err = _call(method, url, payload, timeout, accept)
        if err is None and status is not None and status < 500:
            return status, body, elapsed, attempt, notes
        reason = f"{type(err).__name__}: {err}" if err is not None else f"HTTP {status}"
        notes.append(f"attempt {attempt} {reason} after {elapsed:.1f}s")
        if attempt == 1:
            continue
        return status, body, elapsed, attempt, notes
    return None, b"", 0.0, 2, notes


def _json(body):
    try:
        return json.loads(body.decode("utf-8"))
    except Exception:
        return None


def _card_from_check(status, body, accept_stream):
    if accept_stream:
        card = None
        text = body.decode("utf-8", errors="replace")
        for block in text.split("\n\n"):
            line = next((part for part in block.splitlines() if part.startswith("data:")), "")
            if not line:
                continue
            event = _json(line[len("data:"):].strip().encode("utf-8"))
            if isinstance(event, dict) and isinstance(event.get("card"), dict):
                card = event["card"]
        return card
    payload = _json(body)
    if isinstance(payload, dict) and payload.get("verdict"):
        return payload
    return None


def _chart_ok(payload):
    chart = payload.get("chart") if isinstance(payload, dict) else None
    return isinstance(chart, dict) and isinstance(chart.get("spec"), dict)


def _rules_text(payload):
    parts = [str(payload.get("note") or "")]
    for cite in payload.get("citations") or []:
        if isinstance(cite, dict):
            parts.append(str(cite.get("quoted_claim") or ""))
            parts.append(str(cite.get("url") or ""))
    return " ".join(parts)


def main(base):
    ok = True
    print(f"base {base}", flush=True)

    status, body, elapsed, attempt, notes = request_json("GET", "/samples/closed", base, timeout=60)
    sample = _json(body) if status == 200 else None
    retry = f", retried ({'; '.join(notes)})" if notes else ""
    ok &= _line(
        isinstance(sample, dict) and sample.get("situation") == "CPT" and bool((sample or {}).get("posting")),
        f"closed sample GET /samples/closed {status} in {elapsed:.1f}s attempt {attempt}{retry}",
    )
    if not isinstance(sample, dict):
        print("stopped: closed sample did not load", flush=True)
        return 1

    status, body, elapsed, attempt, notes = request_json(
        "POST", "/check", base,
        {"posting": sample["posting"], "situation": sample["situation"]},
        timeout=180, accept="text/event-stream",
    )
    card = _card_from_check(status, body, True)
    quote = ((card or {}).get("evidence") or {}).get("quote") or ""
    retry = f", retried ({'; '.join(notes)})" if notes else ""
    ok &= _line(
        isinstance(card, dict) and card.get("verdict") == "CLOSED",
        f"closed verdict {None if card is None else card.get('verdict')} in {elapsed:.1f}s attempt {attempt}{retry}",
    )
    ok &= _line(CITIZENSHIP in quote, "closed quote contains the citizenship line")
    ok &= _line(
        isinstance(card, dict) and card.get("history") is None and card.get("charts") is None,
        "closed card has no history and no charts",
    )

    status, body, elapsed, attempt, notes = request_json("GET", "/samples/risk", base, timeout=60)
    risk = _json(body) if status == 200 else None
    retry = f", retried ({'; '.join(notes)})" if notes else ""
    ok &= _line(
        isinstance(risk, dict) and risk.get("situation") == "CPT" and bool((risk or {}).get("posting")),
        f"risk sample GET /samples/risk {status} in {elapsed:.1f}s attempt {attempt}{retry}",
    )
    if not isinstance(risk, dict):
        print("stopped: risk sample did not load", flush=True)
        return 1

    status, body, elapsed, attempt, notes = request_json(
        "POST", "/check", base,
        {"posting": risk["posting"], "situation": risk["situation"]},
        timeout=180, accept="text/event-stream",
    )
    risk_card = _card_from_check(status, body, True)
    risk_quote = ((risk_card or {}).get("evidence") or {}).get("quote") or ""
    charts = (risk_card or {}).get("charts") or {}
    retry = f", retried ({'; '.join(notes)})" if notes else ""
    ok &= _line(
        isinstance(risk_card, dict) and risk_card.get("verdict") == "OPEN WITH RISK",
        f"risk verdict {None if risk_card is None else risk_card.get('verdict')} in {elapsed:.1f}s attempt {attempt}{retry}",
    )
    ok &= _line(
        "US work authorization required" in risk_quote,
        "risk quote contains US work authorization required",
    )
    ok &= _line(
        isinstance(charts, dict) and isinstance((charts.get("trend") or {}).get("spec"), dict)
        and isinstance((charts.get("wage_levels") or {}).get("spec"), dict),
        "risk card has the trend chart and the wage-level chart",
    )
    employer = (risk_card or {}).get("employer_name") or "Grainger"
    ok &= _line(bool(employer), f"follow-ups use employer {employer!r}")

    for name, question, timeout in ASKS:
        status, body, elapsed, attempt, notes = request_json(
            "POST", "/ask", base, {"employer": employer, "question": question}, timeout=timeout,
        )
        payload = _json(body) if status == 200 else None
        retry = f", retried ({'; '.join(notes)})" if notes else ""
        if not isinstance(payload, dict):
            ok &= _line(False, f"{name} ask HTTP {status} in {elapsed:.1f}s attempt {attempt}{retry}")
            continue
        if name == "rules":
            cites = payload.get("citations") or []
            text = _rules_text(payload).lower()
            official = any(
                isinstance(cite, dict) and any(
                    host in str(cite.get("url") or "")
                    for host in ("uscis.gov", "ecfr.gov", "dhs.gov", "studyinthestates.dhs.gov")
                )
                for cite in cites
            )
            cap_gap = "cap-gap" in text or "cap gap" in text
            ok &= _line(
                payload.get("ok") is True and len(cites) >= 1 and cap_gap and official and status != 503,
                f"rules ask citations={len(cites)} cap-gap={cap_gap} official={official} in {elapsed:.1f}s attempt {attempt}{retry}",
            )
        else:
            ok &= _line(
                payload.get("ok") is True and _chart_ok(payload),
                f"{name} ask chart={_chart_ok(payload)} route={payload.get('route')} in {elapsed:.1f}s attempt {attempt}{retry}",
            )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_BASE))
