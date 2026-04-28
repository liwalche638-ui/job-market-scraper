import logging
import time
import random
import requests
from bs4 import BeautifulSoup
from .base_scraper import BaseScraper

log = logging.getLogger(__name__)


class HelloWorkScraper(BaseScraper):
    """
    Scraper for HelloWork job board.

    All parameters are injected via __init__ — this class has no
    knowledge of argparse or sys.argv. Configuration always comes
    from the caller (main.py for CLI, DAG task for Airflow).

    Usage from Airflow:
        scraper = HelloWorkScraper(keyword="mlops", location="Paris")
        jobs = scraper.scrape()

    Usage from main.py (CLI):
        scraper = ScraperFactory.get_scraper(source="hellowork", keyword="mlops")
        jobs = scraper.scrape()
    """

    BASE_URL    = "https://www.hellowork.com/fr-fr/emploi/recherche.html"
    MAX_RETRIES = 3

    def __init__(
        self,
        keyword:   str        = "data engineer",
        contract:  str        = "CDI",
        location:  str | None = None,
        max_pages: int        = 10,
        delay_min: float      = 2.0,
        delay_max: float      = 4.0,
        sort:      str        = "date",
    ):
        super().__init__(keyword=keyword)
        self.contract  = contract
        self.location  = location
        self.max_pages = max_pages
        self.delay_min = delay_min
        self.delay_max = delay_max
        self.sort      = sort

    def scrape(self) -> list:
        """
        Entry point — scrape all pages for the configured parameters.
        Returns a deduplicated list of job dicts.
        """
        log.info(
            "Starting HelloWork scrape — keyword='%s' contract='%s' location='%s'",
            self.keyword, self.contract, self.location or "all",
        )

        all_jobs: list[dict] = []

        for page in range(1, self.max_pages + 1):
            jobs, has_next = self._scrape_page(page)
            all_jobs.extend(jobs)
            log.info("Page %d — %d jobs | running total: %d", page, len(jobs), len(all_jobs))

            if not has_next:
                log.info("Last page reached (%d) — stopping", page)
                break

            time.sleep(random.uniform(self.delay_min, self.delay_max))

        seen: set[str] = set()
        unique = [
            job for job in all_jobs
            if job["url"] and job["url"] not in seen and not seen.add(job["url"])
        ]

        log.info("Scrape complete — %d unique jobs", len(unique))
        return unique

    # ── Private helpers ────────────────────────────────────────

    def _build_params(self, page: int) -> dict:
        """Build the query string parameters for a given page."""
        params = {
            "k":  self.keyword,
            "st": self.sort,
            "c":  self.contract,
            "d":  "all",
            "p":  page,
        }
        if self.location:
            params["l"] = self.location
        return params

    def _scrape_page(self, page: int) -> tuple[list[dict], bool]:
        """
        Scrape a single results page.

        Returns:
            jobs:     Parsed job dicts for this page.
            has_next: Whether a next page exists.
        """
        headers = {
            "User-Agent":      "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Accept-Language": "fr-FR,fr;q=0.9",
            "Accept":          "text/html,application/xhtml+xml",
        }

        soup = self._fetch_with_retry(
            self.BASE_URL,
            params=self._build_params(page),
            headers=headers,
        )
        if soup is None:
            log.warning("Page %d could not be fetched — stopping pagination", page)
            return [], False

        # Target the job list container directly
        job_list = soup.select_one("ul[aria-label='liste des offres']")
        if not job_list:
            log.warning(
                "Job list not found on page %d — "
                "selector may be broken or results exhausted",
                page,
            )
            return [], False

        cards = job_list.select("li")
        if not cards:
            log.warning("No <li> found inside job list on page %d", page)
            return [], False

        log.info("  Page %d — %d cards found", page, len(cards))
        jobs = [job for card in cards if (job := self._parse_card(card)) is not None]

        has_next = bool(
            soup.select_one(
                "[aria-label='Next page'], "
                "[aria-label='Page suivante'], "
                "[class*='pagination__next']:not([disabled])"
            )
        )

        return jobs, has_next

    def _fetch_with_retry(
        self,
        url: str,
        params: dict,
        headers: dict,
    ) -> BeautifulSoup | None:
        """
        GET request with automatic retry and exponential backoff.

          429         → long pause (rate limited)
          403 / 503   → short backoff
          Network err → short backoff
          Other HTTP  → abort immediately (non-recoverable)
        """
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                response = requests.get(url, params=params, headers=headers, timeout=15)
                response.raise_for_status()
                return BeautifulSoup(response.text, "html.parser")

            except requests.HTTPError as exc:
                status = exc.response.status_code if exc.response else "unknown"

                if status == 429:
                    wait = 30 * attempt
                    log.warning("Rate limited (429) — waiting %ds (attempt %d/%d)", wait, attempt, self.MAX_RETRIES)
                    time.sleep(wait)
                elif status in (403, 503):
                    wait = 5 * attempt
                    log.warning("HTTP %s — retrying in %ds (attempt %d/%d)", status, wait, attempt, self.MAX_RETRIES)
                    time.sleep(wait)
                else:
                    log.error("Unrecoverable HTTP %s for %s — aborting", status, url)
                    return None

            except requests.RequestException as exc:
                wait = 5 * attempt
                log.error("Network error (attempt %d/%d): %s — retrying in %ds", attempt, self.MAX_RETRIES, exc, wait)
                time.sleep(wait)

        log.error("All %d attempts failed for %s", self.MAX_RETRIES, url)
        return None

    def _parse_card(self, card) -> dict | None:
        """
        Extract structured data from a single job card.

        Structure observed on HelloWork :
            <li>
                <a href="/suffixe-offre">
                    <p>Job title</p>
                    <p>Company name</p>
                </a>
                <div data-cy="localisationCard">Paris</div>
                <div data-cy="contractCard">CDI</div>
            </li>
        """
        try:
            link_el = card.select_one("a[href]")
            if not link_el:
                return None

            # Title and company — 1st and 2nd <p> inside <a>
            paragraphs = link_el.select("p")
            if not paragraphs:
                return None

            title   = paragraphs[0].get_text(strip=True)
            company = paragraphs[1].get_text(strip=True) if len(paragraphs) > 1 else None

            if not title:
                return None

            # URL — rebuild from relative href
            href = link_el.get("href", "")
            url  = href if href.startswith("http") else f"https://www.hellowork.com{href}"

            # Location and contract — reliable data-cy attributes
            location_el = card.select_one("[data-cy='localisationCard']")
            contract_el = card.select_one("[data-cy='contractCard']")

            return {
                "source":          "hellowork",
                "title":           title,
                "company":         company,
                "location":        location_el.get_text(strip=True) if location_el else None,
                "contract_type":   contract_el.get_text(strip=True) if contract_el else None,
                "raw_salary_text": None,  # not available on HelloWork listing page
                "url":             url,
            }

        except Exception as exc:
            log.debug("Unexpected error parsing job card: %s", exc)
            return None