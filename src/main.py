import csv
import logging
from pathlib import Path

from client import UubRealEstateClient
from validator import RealEstateLot, parse_and_validate_lot

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("main")


def export_to_csv(lots: list[RealEstateLot], output_path: Path) -> None:
    """Save validated real estate lots to a CSV file (UTF-8 with BOM for Excel compatibility)."""
    if not lots:
        logger.warning("No validated lots available to export.")
        return

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(RealEstateLot.model_fields.keys())

    with output_path.open(mode="w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for lot in lots:
            writer.writerow(lot.model_dump())

    logger.info("Successfully exported %d records to %s", len(lots), output_path)


def run_pipeline(pages_to_scan: int = 3, output_file: str = "data/real_estate_lots.csv") -> None:
    """Main ETL pipeline: paginated extraction -> deduplication -> validation -> CSV export."""
    client = UubRealEstateClient(timeout=15, request_delay=0.5)

    seen_ids: set[str] = set()
    validated_lots: list[RealEstateLot] = []
    failed_validation = 0

    for page in range(1, pages_to_scan + 1):
        try:
            raw_lots = client.fetch_page(page=page)
        except Exception as exc:
            logger.error("Failed to fetch page %d: %s", page, exc)
            break

        if not raw_lots:
            logger.info("No lots found on page %d — stopping pagination.", page)
            break

        for raw_lot in raw_lots:
            auction_id = raw_lot.get("auction_id")
            if not auction_id or auction_id in seen_ids:
                continue
            seen_ids.add(auction_id)

            validated = parse_and_validate_lot(raw_lot)
            if validated:
                validated_lots.append(validated)
            else:
                failed_validation += 1

    logger.info(
        "Summary: unique_cards=%d | valid=%d | rejected=%d",
        len(seen_ids),
        len(validated_lots),
        failed_validation,
    )
    export_to_csv(validated_lots, Path(output_file))


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent
    csv_path = project_root / "data" / "real_estate_lots.csv"

    run_pipeline(pages_to_scan=3, output_file=str(csv_path))