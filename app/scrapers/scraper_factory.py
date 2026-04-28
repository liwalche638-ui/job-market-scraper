from app.scrapers.base_scraper import BaseScraper

from .hellowork_scraper import HelloWorkScraper


class ScraperFactory:
    """
    Factory to instantiate scrapers dynamically.

    All scraper parameters are passed explicitly so the factory
    stays compatible with both CLI and Airflow callers.
    Adding a new scraper = one new import + one new elif block.
    """

    @staticmethod
    def get_scraper(
        source: str,
        keyword:   str        = "data engineer",
        contract:  str        = "CDI",
        location:  str | None = None,
        max_pages: int        = 10,
        delay_min: float      = 2.0,
        delay_max: float      = 4.0,
        sort:      str        = "date",
    ) -> BaseScraper:
        """
        Instantiate and return the scraper for the given source.

        Raises:
            ValueError: If the source is not registered.
        """
        params = dict(
            keyword=keyword,
            contract=contract,
            location=location,
            max_pages=max_pages,
            delay_min=delay_min,
            delay_max=delay_max,
            sort=sort,
        )

        if source == "hellowork":
            return HelloWorkScraper(**params)

        raise ValueError(
            f"Unknown scraper: '{source}'. "
            f"Available sources: ['hellowork']"
        )