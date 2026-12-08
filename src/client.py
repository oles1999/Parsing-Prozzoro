import json
import logging
import re
import time
from typing import Any

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


class UubRealEstateClient:
    """HTTP client and HTML parser for the UUB (Prozorro.Sale) real estate catalog."""

    def __init__(
        self,
        base_url: str = "https://sale.uub.com.ua",
        timeout: int = 15,
        request_delay: float = 0.5,
    ) -> None:
        self.BASE_URL = base_url
        self.CATALOG_URL = f"{self.BASE_URL}/auctions/realestatesale"
        self.timeout = timeout
        self.request_delay = request_delay
        self.session = self._build_session()

    def _build_session(self) -> requests.Session:
        session = requests.Session()
        session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
                ),
                "Accept-Language": "uk-UA,uk;q=0.9,en;q=0.8",
            }
        )
        retry_strategy = Retry(
            total=3,
            backoff_factor=1.0,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session

    def fetch_page(self, page: int = 1) -> list[dict[str, Any]]:
        """Fetch a single catalog page and extract raw auction card fields."""
        params = {"page": page} if page > 1 else {}
        logger.info("Fetching catalog page: %s (page=%d)", self.CATALOG_URL, page)

        time.sleep(self.request_delay)
        response = self.session.get(self.CATALOG_URL, params=params, timeout=self.timeout)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        container = soup.find("div", id="pnList")
        if not container:
            logger.warning("Container #pnList not found on page %d", page)
            return []

        cards = container.find_all("div", id=re.compile(r"^pn_Record_"))
        raw_lots: list[dict[str, Any]] = []

        for card in cards:
            id_span = card.find("span", class_="text-primary small")
            title_span = card.find("span", attrs={"data-csp-click": "ShowPage"})
            desc_span = card.find("span", class_="truncate mb-2")

            if not id_span or not title_span:
                continue

            auction_id = id_span.get_text(strip=True)
            title = title_span.get_text(strip=True)
            description = desc_span.get_text(strip=True) if desc_span else ""

            # Extract relative URL from data-csp-args='["auction/..."]'
            relative_path = f"auction/{auction_id}"
            raw_args = title_span.get("data-csp-args")
            if raw_args:
                try:
                    parsed_args = json.loads(raw_args)
                    if isinstance(parsed_args, list) and parsed_args:
                        relative_path = parsed_args[0].lstrip("/")
                except json.JSONDecodeError:
                    pass

            # Extract starting price from card text (e.g. "22 500 000.00 грн.")
            card_text = card.get_text(" ", strip=True)
            price_match = re.search(r"([\d\s]+[.,]\d{2})\s*грн\.", card_text)
            raw_price = price_match.group(1) if price_match else ""

            raw_lots.append(
                {
                    "auction_id": auction_id,
                    "title": title,
                    "description": description,
                    "raw_price": raw_price,
                    "source_url": f"{self.BASE_URL}/{relative_path}",
                }
            )

        return raw_lots