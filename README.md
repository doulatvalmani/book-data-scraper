# Book Data Scraper → Google Sheets / CSV

A production-style Python web scraper that extracts structured product data
(title, price, stock, rating, category) from every book across every category
on [books.toscrape.com](https://books.toscrape.com) — a public sandbox site
built for scraping practice — and exports it to CSV or directly into a
Google Sheet.

Built as a portfolio sample to demonstrate common freelance scraping-project
patterns: pagination handling, error/retry logic, rate limiting, structured
data export, and optional Google Sheets integration.

## What it does

- Crawls all 50 categories and ~1,000 product pages
- Extracts: title, price (GBP), availability text, exact stock count, star
  rating (1–5), category, UPC, and product URL
- Handles pagination automatically within each category
- Retries failed requests (network hiccups, timeouts) up to 3x with backoff
- Adds a polite delay between requests to avoid hammering the server
- Exports clean, structured data to CSV
- Optional: pushes the same data straight into a Google Sheet via a service
  account (`push_to_sheets.py`)

## Tech stack

- Python 3
- `requests` + `BeautifulSoup4` for scraping/parsing
- `gspread` + `google-auth` for the optional Google Sheets export
- Dataclasses for clean, typed data structures
- `argparse` for CLI options
- `logging` for progress/error visibility (instead of raw prints)

## Usage

```bash
pip install -r requirements.txt

# Full scrape, saved to books_data.csv
python scrape_books.py --output books_data.csv

# Quick test run — only first 2 pages per category
python scrape_books.py --output books_data.csv --max-pages 2

# Optional: push the CSV straight into a Google Sheet
pip install gspread google-auth
python push_to_sheets.py --csv books_data.csv --sheet-name "Book Scraper Output"

# Optional: turn the raw CSV into a polished, formatted Excel report
python format_report.py --csv books_data.csv --output books_report.xlsx
```

`format_report.py` produces a client-ready `.xlsx` with:
- Bold header row + frozen header (stays visible while scrolling)
- AutoFilter / Excel Table (sort & filter dropdowns on every column)
- Currency formatting (£) on price
- Color-scale conditional formatting on star rating
- Auto-fit column widths
- A second "Summary by Category" tab (book count, avg price, avg rating per category)

See the docstring at the top of `push_to_sheets.py` for the one-time Google
Cloud service account setup (enable Sheets + Drive API, download
`credentials.json`, share the target sheet with the service account email).

## Sample output

`sample_output_preview.csv` in this folder shows the exact shape of the data
this script produces — 20 sample rows matching the site's known structure,
for a quick preview without running the scraper yourself. Running the actual
script produces the full ~1,000-row dataset with live/current data.

| title | price_gbp | availability | in_stock_count | rating | category |
|---|---|---|---|---|---|
| A Light in the Attic | 51.77 | In stock (22 available) | 22 | 3 | Poetry |
| Sapiens: A Brief History of Humankind | 54.23 | In stock (20 available) | 20 | 5 | History |
| Sharp Objects | 47.82 | In stock (20 available) | 20 | 4 | Mystery |

## Adapting this for a client project

This same pattern (session + retry logic + pagination walk + dataclass +
CSV/Sheets export) is the backbone for most "scrape site X into a
spreadsheet" Upwork jobs — the site-specific part is just swapping out the
CSS selectors in `parse_book_listing_page()` and `parse_book_detail()` for
the target site's HTML structure.
