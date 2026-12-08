# Prozorro.Sale Real Estate Scraper (`ParsingProzzoro`)

A modular Python ETL pipeline for collecting, normalizing, and validating commercial and residential real estate auction listings from the **Ukrainian Universal Exchange (UUB / Prozorro.Sale)** catalog (`sale.uub.com.ua`).

## Key Features

- **Resilient HTTP Client (`requests` + `urllib3`)**: Uses persistent `requests.Session` connection pooling, browser-like headers, polite request throttling, and automatic exponential-backoff retries on transient server errors (`429`, `500`, `502`, `503`, `504`).
- **Targeted HTML Parsing (`BeautifulSoup4`)**: Extracts auction identifiers, titles, descriptions, starting prices (UAH), and direct source URLs from `data-csp-args` attributes.
- **Regex Feature Extraction**: Automatically parses property area in square meters (`кв.м`, `м2`, `м²`) from unstructured Ukrainian listing titles and descriptions.
- **Strict Data Validation (`Pydantic v2`)**: Enforces schema types, positive numeric constraints, whitespace normalization, and automatic rejection of malformed records before export.
- **Clean Dataset Export**: Deduplicates listings by `auction_id` across paginated catalog pages and exports validated records to UTF-8 (with BOM) CSV files ready for Excel or downstream analytics.

## Project Structure

```text
ParsingProzzoro/
├── data/
│   └── real_estate_lots.csv    # Generated output dataset (ignored in git)
├── src/
│   ├── client.py               # HTTP session management and HTML catalog parser
│   ├── validator.py            # Pydantic schema, regex area extractor, and price cleaner
│   └── main.py                 # Pagination loop, deduplication, and CSV export pipeline
├── requirements.txt            # Project dependencies
└── README.md