"""Official pages for the guidance corpus. Fetched once by offline/fetch_corpus.py.

Allowed hosts are the agencies in the Phase 5 brief, plus the Federal Register for two
documents that those sites do not quote (D-094, PROPOSED): the proclamation that states
the 17.8 percent figure, and the proposed $103,265 fee rule.
"""
from urllib.parse import urlparse

ALLOWED_HOSTS = frozenset({
    "www.uscis.gov",
    "uscis.gov",
    "studyinthestates.dhs.gov",
    "www.ice.gov",
    "ice.gov",
    "www.dhs.gov",
    "dhs.gov",
    "www.dol.gov",
    "dol.gov",
    "flag.dol.gov",
    "isso.columbia.edu",
    "www.federalregister.gov",
    "federalregister.gov",
})

# id, agency label, URL. The script refuses any URL whose host is not ALLOWED_HOSTS.
PAGES = [
    {"id": "uscis-opt", "source": "uscis",
     "url": "https://www.uscis.gov/working-in-the-united-states/students-and-exchange-visitors/optional-practical-training-opt-for-f-1-students"},
    {"id": "uscis-stem-opt", "source": "uscis",
     "url": "https://www.uscis.gov/working-in-the-united-states/students-and-exchange-visitors/optional-practical-training-extension-for-stem-students-stem-opt"},
    {"id": "uscis-h1b", "source": "uscis",
     "url": "https://www.uscis.gov/working-in-the-united-states/h-1b-specialty-occupations"},
    {"id": "uscis-h1b-cap", "source": "uscis",
     "url": "https://www.uscis.gov/working-in-the-united-states/temporary-workers/h-1b-specialty-occupations/h-1b-cap-season"},
    {"id": "uscis-h1b-faq", "source": "uscis",
     "url": "https://www.uscis.gov/newsroom/alerts/h-1b-faq"},
    {"id": "uscis-proclamation", "source": "uscis",
     "url": "https://www.uscis.gov/newsroom/alerts/presidential-proclamation-on-restriction-on-entry-of-certain-nonimmigrant-workers"},
    {"id": "uscis-weighted-selection", "source": "uscis",
     "url": "https://www.uscis.gov/newsroom/news-releases/dhs-changes-process-for-awarding-h-1b-work-visas-to-better-protect-american-workers"},
    {"id": "sits-cpt", "source": "study_in_the_states",
     "url": "https://studyinthestates.dhs.gov/sevis-help-hub/student-records/fm-student-employment/f-1-curricular-practical-training-cpt"},
    {"id": "sits-opt", "source": "study_in_the_states",
     "url": "https://studyinthestates.dhs.gov/sevis-help-hub/student-records/fm-student-employment/f-1-optional-practical-training-opt"},
    {"id": "sits-training", "source": "study_in_the_states",
     "url": "https://studyinthestates.dhs.gov/students/training-opportunities-in-the-united-states"},
    {"id": "sits-apply", "source": "study_in_the_states",
     "url": "https://studyinthestates.dhs.gov/students/work/applying-for-practical-training"},
    {"id": "sits-stem-eligibility", "source": "study_in_the_states",
     "url": "https://studyinthestates.dhs.gov/stem-opt-hub/for-students/students-determining-stem-opt-extension-eligibility"},
    {"id": "sits-i983", "source": "study_in_the_states",
     "url": "https://studyinthestates.dhs.gov/stem-opt-hub/for-students/students-and-the-form-i-983"},
    {"id": "sits-stem-hub", "source": "study_in_the_states",
     "url": "https://studyinthestates.dhs.gov/stem-opt-hub"},
    {"id": "ice-practical-training", "source": "ice",
     "url": "https://www.ice.gov/sevis/practical-training"},
    {"id": "ice-sevis", "source": "ice",
     "url": "https://www.ice.gov/sevis"},
    {"id": "dol-wages", "source": "dol",
     "url": "https://www.dol.gov/agencies/eta/foreign-labor/wages"},
    {"id": "dol-h1b", "source": "dol",
     "url": "https://www.dol.gov/agencies/eta/foreign-labor/programs/h-1b"},
    {"id": "dol-prevailing-wage", "source": "dol",
     "url": "https://flag.dol.gov/programs/prevailingwages"},
    {"id": "fr-proclamation-11069", "source": "federal_register",
     "url": "https://www.federalregister.gov/documents/full_text/html/2026/09/23/2026-19554.html"},
    {"id": "fr-h1b-fee-proposed", "source": "federal_register",
     "title": "Fee for Certain H-1B Petitions",
     "url": "https://www.federalregister.gov/documents/full_text/html/2026/08/25/2026-17324.html"},
    {"id": "isso-cpt", "source": "columbia_isso",
     "url": "https://isso.columbia.edu/content/f-1-cpt-curricular-practical-training"},
    {"id": "isso-opt-post", "source": "columbia_isso",
     "url": "https://isso.columbia.edu/content/f-1-opt-optional-practical-training-after-your-degree-program"},
    {"id": "isso-opt-pre", "source": "columbia_isso",
     "url": "https://isso.columbia.edu/content/f-1-opt-optional-practical-training-during-your-degree-program"},
    {"id": "isso-stem", "source": "columbia_isso",
     "url": "https://isso.columbia.edu/content/f-1-stem-opt-extension"},
]


class SourceRejected(ValueError):
    pass


def host_of(url: str) -> str:
    parsed = urlparse(url or "")
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise SourceRejected(f"not an http(s) URL: {url}")
    return parsed.hostname.lower()


def assert_allowed(url: str) -> str:
    """Return the host, or raise if this URL is not an official corpus page."""
    host = host_of(url)
    if host not in ALLOWED_HOSTS:
        raise SourceRejected(f"host {host} is not in the guidance corpus allowlist")
    return host
