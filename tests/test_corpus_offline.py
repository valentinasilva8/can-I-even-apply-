"""Offline corpus text: allowlist, HTML extraction, chunk metadata. No network."""
from offline.corpus_text import (
    chunk_page,
    extract_ecfr_paragraph,
    extract_html,
    read_page,
    render_page,
    strip_page_boilerplate,
)
from offline.sources import PAGES, SourceRejected, assert_allowed


def test_allowlist_accepts_official_hosts_and_rejects_others():
    assert assert_allowed("https://www.uscis.gov/opt") == "www.uscis.gov"
    assert assert_allowed("https://studyinthestates.dhs.gov/students") == "studyinthestates.dhs.gov"
    assert assert_allowed("https://isso.columbia.edu/content/f-1-stem-opt-extension") == "isso.columbia.edu"
    assert assert_allowed("https://www.federalregister.gov/documents/x") == "www.federalregister.gov"
    assert assert_allowed("https://www.ecfr.gov/current/title-8/section-214.2") == "www.ecfr.gov"
    assert assert_allowed("https://www.e-verify.gov/faq/stem-opt") == "www.e-verify.gov"
    for url in ("https://example.com/uscis.gov", "https://uscis.gov.evil.test/opt", "notaurl", "file:///tmp/x"):
        try:
            assert_allowed(url)
        except SourceRejected:
            continue
        raise AssertionError(f"allowed a non-corpus URL: {url}")


def test_every_listed_page_is_on_the_allowlist():
    assert len(PAGES) >= 15
    ids = [p["id"] for p in PAGES]
    assert len(ids) == len(set(ids))
    for page in PAGES:
        assert_allowed(page["url"])


def test_extract_html_drops_nav_script_and_site_banner():
    html = """
    <html><head><title>OPT for F-1 Students | USCIS</title>
    <script>secret tracker</script></head>
    <body><nav>Home Jobs</nav>
    <p>Skip to main content</p>
    <p>An official website of the United States government</p>
    <h1>Optional Practical Training</h1>
    <p>OPT is permission to work in a job related to the student's major.</p>
    <footer>Contact us</footer></body></html>
    """
    extracted = extract_html(html)
    assert extracted["title"] == "OPT for F-1 Students | USCIS"
    assert "permission to work" in extracted["text"]
    assert "secret tracker" not in extracted["text"]
    assert "Skip to main content" not in extracted["text"]
    assert "official website of the United States government" not in extracted["text"]
    assert "Home Jobs" not in extracted["text"]
    assert "Contact us" not in extracted["text"]


def test_ecfr_paragraph_keeps_one_letter_and_does_not_use_the_page_cap():
    body = "An F-1 student may accept practical training related to the major. " * 600
    html = (
        '<div id="p-214.2(e)(1)(F)"><p>(F) After-sales services must not be the student paragraph.</p></div>'
        '<div id="p-214.2(e)"><p>(e) Other class.</p></div>'
        '<div id="p-214.2(f)">'
        '<p><span class="paren">(</span>f<span class="paren">)</span> Students.</p>'
        f"<p>{body}</p>"
        '<p>This paragraph (f)(10) allows practical training.</p>'
        "</div>"
        '<div id="p-214.2(g)"><p>(g) Representatives to international organizations must not appear here.</p></div>'
    )
    extracted = extract_ecfr_paragraph(html, "f")
    assert extracted["title"].startswith("(f) Students")
    assert "practical training related to the major" in extracted["text"]
    assert "This paragraph (f)(10)" in extracted["text"]
    assert "( f )" not in extracted["text"]
    assert "international organizations" not in extracted["text"]
    assert "After-sales" not in extracted["text"]
    assert extracted["truncated"] is False
    assert len(extracted["text"]) > 24000
    missing = extract_ecfr_paragraph("<p>no paragraph div</p>", "f")
    assert missing["error"]
    assert missing["text"] == ""


def test_chunking_drops_headers_nav_and_the_photo_alert():
    page = {
        "id": "uscis-opt",
        "url": "https://www.uscis.gov/opt",
        "title": "Optional Practical Training (OPT) for F-1 Students | USCIS",
        "fetch_date": "2026-12-04",
        "text": """
Optional Practical Training (OPT) for F-1 Students | USCIS Skip to main content
- Sign In
- Create Account
Alert Type info
ALERT: Please remember that photos submitted to USCIS must be unmounted and unretouched. Unretouched means the photos must not be edited or digitally enhanced.
## Breadcrumb
- Home
- Students
## Optional Practical Training
## Quick Links:
- Types of OPT
- Applying
Federal law limits unemployment on post-completion OPT to 90 days. A student may not work past that limit without a new authorization.
""",
    }
    cleaned = strip_page_boilerplate(page["text"])
    assert "Skip to main content" not in cleaned
    assert "unretouched" not in cleaned
    assert "Breadcrumb" not in cleaned
    assert "Quick Links" not in cleaned
    assert "90 days" in cleaned
    chunks = chunk_page(page)
    assert chunks
    assert "unretouched" not in chunks[0]["text"]
    assert "90 days" in chunks[0]["text"]


def test_regulation_keeps_the_practical_training_rule_in_one_chunk():
    earlier = "An F-1 student may work on campus under paragraph (f)(9). " * 30
    rule = (
        "(10) Practical training. Practical training may be authorized to an F-1 student "
        "who has been lawfully enrolled for one full academic year. "
        "(i) Curricular practical training. An F-1 student may be authorized by the DSO "
        "to participate in curricular practical training that is an integral part of the curriculum."
    )
    page = {
        "id": "cfr-214-2-f",
        "url": "https://www.ecfr.gov/current/title-8/chapter-I/subchapter-B/part-214/section-214.2",
        "title": "(f) Students",
        "fetch_date": "2026-12-05",
        "text": earlier + rule,
    }
    chunks = chunk_page(page)
    holding = [c for c in chunks if "one full academic year" in c["text"] and "Curricular practical training" in c["text"]]
    assert len(holding) == 1
    assert "work on campus" not in holding[0]["text"]


def test_page_roundtrip_keeps_url_title_and_fetch_date():
    page = {
        "id": "uscis-opt",
        "source": "uscis",
        "url": "https://www.uscis.gov/opt",
        "title": 'OPT "F-1"',
        "fetch_date": "2026-12-04",
        "text": "A" * 400,
        "truncated": False,
    }
    loaded = read_page(render_page(page))
    assert loaded["url"] == page["url"]
    assert loaded["title"] == page["title"]
    assert loaded["fetch_date"] == "2026-12-04"
    assert loaded["text"] == page["text"]
    chunks = chunk_page(loaded)
    assert len(chunks) == 1
    assert chunks[0]["id"] == "uscis-opt-000"
    assert chunks[0]["url"] == page["url"]
    assert chunks[0]["title"] == page["title"]
    assert chunks[0]["fetch_date"] == "2026-12-04"


def test_long_page_splits_and_each_chunk_cites_the_page():
    paragraph = "Students on F-1 status may work only with the right authorization. " * 40
    page = {
        "id": "sits-opt",
        "url": "https://studyinthestates.dhs.gov/opt",
        "title": "OPT",
        "fetch_date": "2026-12-04",
        "text": "\n\n".join([paragraph, paragraph, paragraph]),
    }
    chunks = chunk_page(page)
    assert len(chunks) >= 2
    assert [c["id"] for c in chunks] == [f"sits-opt-{i:03d}" for i in range(len(chunks))]
    for chunk in chunks:
        assert chunk["url"] == page["url"]
        assert chunk["fetch_date"] == page["fetch_date"]
        assert len(chunk["text"]) >= 280
