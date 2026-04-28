from abc import ABC, abstractmethod


class BaseScraper(ABC):
    """
    Abstract base class for all job scrapers.
    Every scraper must implement the scrape() method.
    """

    def __init__(self, keyword: str = "data engineer"):
        self.keyword = keyword

    @abstractmethod
    def scrape(self) -> list:
        """
        Main scraping method.
        Must return a list of job dictionaries.
        """
        pass