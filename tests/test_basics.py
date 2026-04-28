# tests/test_basics.py

import pytest
import json
from pathlib import Path
from app.scrapers.scraper_factory import ScraperFactory
from app.scrapers.hellowork_scraper import HelloWorkScraper
from app.main import parse_args


FIXTURE_PATH = Path(__file__).parent.parent / "data" / "raw" / "hellowork_sample.json"

SAMPLE_JOBS = {
    "source": "hellowork",
    "total_jobs": 2,
    "jobs": [
        {
            "source": "hellowork",
            "title": "Data Engineer H/F",
            "url": "https://www.hellowork.com/emploi/data-engineer-1.html",
            "company": "Datadog",
            "location": "Paris",
            "raw_salary_text": "55K - 70K€",
        },
        {
            "source": "hellowork",
            "title": "Senior Data Engineer",
            "url": "https://www.hellowork.com/emploi/data-engineer-2.html",
            "company": "BlaBlaCar",
            "location": "Paris",
            "raw_salary_text": None,
        },
    ],
}


@pytest.fixture(autouse=True)
def ensure_fixture():
    """Create the fixture file if it doesn't exist, overwrite it if it does."""
    FIXTURE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(FIXTURE_PATH, "w", encoding="utf-8") as f:
        json.dump(SAMPLE_JOBS, f, ensure_ascii=False, indent=2)
    yield


# ── 1. Factory instancie le bon scraper ───────────────────────

def test_factory_returns_scraper():
    scraper = ScraperFactory.get_scraper("hellowork")
    assert isinstance(scraper, HelloWorkScraper)


# ── 2. Erreur si source inconnue ──────────────────────────────

def test_unknown_source_raises():
    with pytest.raises(ValueError):
        ScraperFactory.get_scraper("linkedin")


# ── 3. Arguments CLI ont les bons défauts ─────────────────────

def test_parse_args_defaults():
    args = parse_args([])
    assert args.source    == "hellowork"
    assert args.keyword   == "data engineer"
    assert args.contract  == "CDI"
    assert args.location  is None
    assert args.max_pages == 10


# ── 4. Les jobs ont les bonnes clés ───────────────────────────

def test_output_schema():
    with open(FIXTURE_PATH, encoding="utf-8") as f:
        jobs = json.load(f)["jobs"]

    required_keys = {"title", "url", "source"}
    for job in jobs:
        assert required_keys.issubset(job.keys())