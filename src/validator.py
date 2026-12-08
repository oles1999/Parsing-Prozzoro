import logging
import re
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator

logger = logging.getLogger(__name__)


class RealEstateLot(BaseModel):
    """Validated real estate auction lot schema with a direct source URL."""

    auction_id: str = Field(..., min_length=8)
    title: str = Field(..., min_length=5)
    start_price_uah: float = Field(..., gt=0)
    area_sqm: Optional[float] = Field(default=None, gt=0)
    description: str = Field(default="")
    source_url: str

    @field_validator("title", "description")
    @classmethod
    def clean_whitespace(cls, value: str) -> str:
        return " ".join(value.split())


def extract_area_sqm(text: str) -> Optional[float]:
    """Extract property area in sq. meters from title or description (e.g. '104,8 кв.м.' or '720м2')."""
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:кв\.?\s*м|м2|м²)", text, flags=re.IGNORECASE)
    if not match:
        return None
    try:
        value = float(match.group(1).replace(",", "."))
        return value if value > 0 else None
    except ValueError:
        return None


def parse_price(raw_price: str) -> float:
    """Convert a formatted price string like '22 500 000.00' into a float."""
    cleaned = re.sub(r"\s+", "", raw_price).replace(",", ".")
    return float(cleaned)


def parse_and_validate_lot(raw_data: dict[str, Any]) -> Optional[RealEstateLot]:
    """Validate a raw card dictionary and transform it into a clean RealEstateLot instance."""
    try:
        price_uah = parse_price(raw_data.get("raw_price", ""))
        combined_text = f"{raw_data.get('title', '')} {raw_data.get('description', '')}"
        area = extract_area_sqm(combined_text)

        return RealEstateLot(
            auction_id=raw_data.get("auction_id", ""),
            title=raw_data.get("title", ""),
            start_price_uah=price_uah,
            area_sqm=area,
            description=raw_data.get("description", ""),
            source_url=raw_data.get("source_url", ""),
        )
    except Exception as exc:
        logger.debug(
            "Rejected lot %s during validation: %s",
            raw_data.get("auction_id", "unknown"),
            exc,
        )
        return None