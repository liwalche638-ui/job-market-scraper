import pytest
import json
from pathlib import Path
from app.scrapers.scraper_factory import ScraperFactory

# ── Marqueur custom — skippé par défaut ───────────────────────
# Pour lancer : pytest tests/test_integration.py -v -m integration

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def real_jobs():
    """
    Run a real scrape with minimal params — 1 page, fast delays.
    Results are shared across all tests in this module (scope="module").
    """
    scraper = ScraperFactory.get_scraper(
        source="hellowork",
        keyword="data engineer",
        location="Paris",
        max_pages=1,
        delay_min=1.0,
        delay_max=2.0,
    )
    return scraper.scrape()


def test_returns_results(real_jobs):
    """HelloWork must return at least one job for 'data engineer' in Paris."""
    assert len(real_jobs) > 0, "No jobs returned — scraper may be broken"


def test_jobs_have_required_fields(real_jobs):
    """Every job must have title, url and source."""
    required_keys = {"title", "url", "source"}
    for job in real_jobs:
        assert required_keys.issubset(job.keys())


def test_urls_point_to_hellowork(real_jobs):
    """All URLs must be valid HelloWork links."""
    for job in real_jobs:
        assert job["url"].startswith("https://www.hellowork.com"), (
            f"Unexpected URL : {job['url']}"
        )


def test_source_is_hellowork(real_jobs):
    """Source field must always be 'hellowork'."""
    for job in real_jobs:
        assert job["source"] == "hellowork"


def test_no_duplicate_urls(real_jobs):
    """Deduplication must have worked — no two jobs share the same URL."""
    urls = [job["url"] for job in real_jobs]
    assert len(urls) == len(set(urls)), "Duplicate URLs found"


def test_titles_are_non_empty(real_jobs):
    """Every job must have a non-empty title."""
    for job in real_jobs:
        assert job["title"] and len(job["title"].strip()) > 0


def test_save_real_results(real_jobs, tmp_path):
    """Real results can be serialized to JSON without errors."""
    output = tmp_path / "hellowork_integration.json"
    payload = {
        "source": "hellowork",
        "total_jobs": len(real_jobs),
        "jobs": real_jobs,
    }
    with open(output, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    # Reload and verify
    with open(output, encoding="utf-8") as f:
        saved = json.load(f)

    assert saved["total_jobs"] == len(real_jobs)