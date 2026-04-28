import argparse
import logging
from app.scrapers.scraper_factory import ScraperFactory
from app.utils.save_json import save_jobs_to_json

log = logging.getLogger(__name__)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """
    Parse CLI arguments.

    All scraping parameters are defined here — this is the single
    entry point for configuration, whether called from the terminal
    or from a test. Never call this inside Airflow tasks.

    Args:
        argv: Explicit argument list. Defaults to sys.argv when None.
              Pass a list in tests to avoid reading sys.argv.
    """
    parser = argparse.ArgumentParser(
        description="Job Market Scraper",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--source", "-s",
        type=str,
        default="hellowork",
        choices=["hellowork"],          # extend as new scrapers are added
        help="Job board to scrape",
    )
    parser.add_argument(
        "--keyword", "-k",
        type=str,
        default="data engineer",
        help="Job search keyword",
    )
    parser.add_argument(
        "--contract", "-c",
        type=str,
        default="CDI",
        choices=["CDI", "CDD", "freelance", "stage", "alternance"],
        help="Contract type filter",
    )
    parser.add_argument(
        "--location", "-l",
        type=str,
        default=None,
        help="City or region (e.g. 'Paris'). Omit for all of France.",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=10,
        help="Maximum number of result pages to scrape",
    )
    parser.add_argument(
        "--delay-min",
        type=float,
        default=2.0,
        help="Minimum delay between requests in seconds",
    )
    parser.add_argument(
        "--delay-max",
        type=float,
        default=4.0,
        help="Maximum delay between requests in seconds",
    )
    parser.add_argument(
        "--sort",
        type=str,
        default="date",
        choices=["date", "relevance"],
        help="Sort order for results",
    )

    return parser.parse_args(argv)


def run_scraping(args: argparse.Namespace) -> None:
    """
    Orchestrate the scraping pipeline.

    Accepts an explicit args object so this function can be called
    from Airflow (with hardcoded values) or from the CLI (with parsed args)
    without any dependency on sys.argv.
    """
    log.info("Job Market Scraper started — source='%s' keyword='%s'", args.source, args.keyword)

    scraper = ScraperFactory.get_scraper(
        source=args.source,
        keyword=args.keyword,
        contract=args.contract,
        location=args.location,
        max_pages=args.max_pages,
        delay_min=args.delay_min,
        delay_max=args.delay_max,
        sort=args.sort,
    )

    jobs = scraper.scrape()
    save_jobs_to_json(jobs, args.source)

    log.info("Scraping finished — %d jobs saved", len(jobs))


# Only reached when running as a standalone script — never executed by Airflow
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    run_scraping(parse_args())