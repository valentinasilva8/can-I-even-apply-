"""Fetch official guidance pages once and save them under data/corpus/pages.

The running app does not import this module and does not download these sites.
Each saved file records the URL, the page title, and the fetch date.
A page that redirects off the allowlist, or that comes back as a bot challenge,
is recorded in data/corpus/fetch_report.json and is not saved.
"""
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from offline.corpus_text import extract_ecfr_paragraph, extract_html, render_page  # noqa: E402
from offline.sources import PAGES, SourceRejected, assert_allowed  # noqa: E402

PAGES_DIR = ROOT / "data" / "corpus" / "pages"
REPORT_PATH = ROOT / "data" / "corpus" / "fetch_report.json"
MIN_TEXT = 400
# Some agency sites reject a browser UA and some reject a script UA. Try both.
USER_AGENTS = (
    "CanIEvenApplyCorpus/1.0 (educational offline fetch)",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
)
CHALLENGE = ("just a moment", "attention required", "access denied", "cf-browser-verification")


def fetch_date_et() -> str:
    return datetime.now(ZoneInfo("America/New_York")).date().isoformat()


def download(url: str, timeout=40) -> tuple[str, str]:
    """Return (final_url, html). Raises urllib.error.HTTPError or SourceRejected."""
    assert_allowed(url)
    last_error = None
    for agent in USER_AGENTS:
        request = urllib.request.Request(url, headers={"User-Agent": agent, "Accept": "text/html"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                final = response.geturl()
                try:
                    assert_allowed(final)
                except SourceRejected as exc:
                    # A scripted request to eCFR is sent to the Federal Register
                    # access wall. The next user agent may stay on the allowlist.
                    last_error = exc
                    continue
                charset = response.headers.get_content_charset() or "utf-8"
                html = response.read().decode(charset, errors="replace")
            return final, html
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code != 403:
                raise
    raise last_error


def download_with_fallback(url: str, timeout=40) -> tuple[str, str]:
    """urllib first. If the host returns 403, try curl_cffi when it is installed.

    Columbia ISSO sits behind a browser check. curl_cffi is an offline-script
    option only. The app does not import it.
    """
    try:
        return download(url, timeout=timeout)
    except urllib.error.HTTPError as exc:
        if exc.code != 403:
            raise
        try:
            from curl_cffi import requests as curl_requests
        except ImportError:
            raise exc
        assert_allowed(url)
        response = curl_requests.get(url, impersonate="chrome", timeout=timeout)
        if response.status_code != 200:
            raise urllib.error.HTTPError(url, response.status_code, "curl_cffi", hdrs=None, fp=None)
        final = str(response.url)
        assert_allowed(final)
        return final, response.text


def accept_page(extracted: dict) -> str | None:
    """None when the page is usable, otherwise a short reason to skip it."""
    title = (extracted.get("title") or "").strip()
    text = extracted.get("text") or ""
    blob = f"{title}\n{text[:500]}".lower()
    if any(mark in blob for mark in CHALLENGE):
        return "bot challenge, not the article"
    if len(text) < MIN_TEXT:
        return f"extracted text is only {len(text)} characters"
    if not title:
        return "page has no title"
    return None


def save_page(page: dict, directory: Path) -> Path:
    path = directory / f"{page['id']}.md"
    path.write_text(render_page(page))
    return path


def run(pages=None, directory=PAGES_DIR, pause_s=0.4) -> dict:
    directory.mkdir(parents=True, exist_ok=True)
    fetched_on = fetch_date_et()
    saved, skipped = [], []
    for spec in pages or PAGES:
        request_url = (spec.get("fetch_url") or spec["url"]).split("#", 1)[0]
        try:
            assert_allowed(spec["url"])
            assert_allowed(request_url)
        except SourceRejected as exc:
            skipped.append({"id": spec["id"], "url": spec["url"], "reason": str(exc)})
            continue
        try:
            final, html = download_with_fallback(request_url)
        except SourceRejected as exc:
            skipped.append({"id": spec["id"], "url": spec["url"], "reason": f"redirect rejected: {exc}"})
            continue
        except urllib.error.HTTPError as exc:
            skipped.append({"id": spec["id"], "url": spec["url"], "reason": f"HTTP {exc.code}"})
            continue
        except urllib.error.URLError as exc:
            skipped.append({"id": spec["id"], "url": spec["url"], "reason": f"URL error: {exc.reason}"})
            continue
        if spec.get("paragraph"):
            extracted = extract_ecfr_paragraph(html, spec["paragraph"])
            if extracted.get("error"):
                skipped.append({"id": spec["id"], "url": final, "reason": extracted["error"]})
                continue
        else:
            extracted = extract_html(html)
        reason = accept_page(extracted)
        if reason:
            skipped.append({"id": spec["id"], "url": final, "reason": reason})
            continue
        page = {
            "id": spec["id"],
            "source": spec["source"],
            "url": spec["url"] if spec.get("paragraph") else final,
            "title": spec.get("title") or extracted["title"],
            "fetch_date": fetched_on,
            "text": extracted["text"],
            "truncated": extracted["truncated"],
        }
        save_page(page, directory)
        saved.append({
            "id": page["id"],
            "url": page["url"],
            "title": page["title"],
            "fetch_date": page["fetch_date"],
            "chars": len(page["text"]),
            "truncated": page["truncated"],
        })
        time.sleep(pause_s)
    report = {
        "fetch_date": fetched_on,
        "saved": saved,
        "skipped": skipped,
        "pages": len(saved),
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2))
    return report


def main():
    report = run()
    print(f"saved {report['pages']} pages on {report['fetch_date']}")
    for row in report["saved"]:
        print(f"  {row['id']}: {row['chars']} chars  {row['title'][:70]}")
    for row in report["skipped"]:
        print(f"  SKIP {row['id']}: {row['reason']}")
    if not report["saved"]:
        sys.exit("no pages saved")


if __name__ == "__main__":
    main()
