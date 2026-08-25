"""
Book Data Scraper — books.toscrape.com
----------------------------------------
Scrapes all books across all categories from books.toscrape.com and exports
the data to a clean CSV file, ready for analysis or import into Google Sheets.

Author: Horizon Tech (Doulat Valmani)
Portfolio sample project — demonstrates web scraping, pagination handling,
error handling/retries, and data export.

Usage:
    python scrape_books.py --output books_data.csv
    python scrape_books.py --output books_data.csv --max-pages 5   # quick test run

Requirements:
    pip install -r requirements.txt
"""

import argparse
import csv
import logging
import re
import time
from dataclasses import dataclass, asdict
from typing import List, Optional

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://books.toscrape.com/"
CATALOGUE_URL = "https://books.toscrape.com/catalogue/"

RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


@dataclass
class Book:
    title: str
    price_gbp: float
    availability: str
    in_stock_count: Optional[int]
    rating: int
    category: str
    upc: str
    product_url: str


def get_soup(url: str, session: requests.Session, retries: int = 3) -> Optional[BeautifulSoup]:
    """Fetch a URL and return a parsed BeautifulSoup object, with basic retry logic."""
    for attempt in range(1, retries + 1):
        try:
            response = session.get(url, timeout=10)
            response.raise_for_status()
            return BeautifulSoup(response.text, "html.parser")
        except requests.RequestException as exc:
            logger.warning("Attempt %d/%d failed for %s: %s", attempt, retries, url, exc)
            time.sleep(1.5 * attempt)
    logger.error("Giving up on %s after %d attempts", url, retries)
    return None


def get_category_links(session: requests.Session) -> List[str]:
    """Collect every category page URL from the homepage sidebar."""
    soup = get_soup(BASE_URL, session)
    if not soup:
        return []

    links = []
    for a in soup.select(".side_categories ul li ul li a"):
        href = a.get("href")
        if href:
            links.append(BASE_URL + href)
    logger.info("Found %d categories", len(links))
    return links


def parse_book_listing_page(soup: BeautifulSoup) -> List[str]:
    """Extract product page links from a category/listing page."""
    urls = []
    for article in soup.select("article.product_pod"):
        a = article.select_one("h3 a")
        if a and a.get("href"):
            href = a["href"].replace("../../../", "").replace("../../", "").replace("../", "")
            urls.append(CATALOGUE_URL + href)
    return urls


def parse_book_detail(url: str, category: str, session: requests.Session) -> Optional[Book]:
    """Scrape a single book's product page for full details."""
    soup = get_soup(url, session)
    if not soup:
        return None

    try:
        title = soup.select_one(".product_main h1").get_text(strip=True)
        price_text = soup.select_one(".product_main .price_color").get_text(strip=True)
        price = float(re.sub(r"[^\d.]", "", price_text))

        availability_text = soup.select_one(".product_main .availability").get_text(strip=True)
        stock_match = re.search(r"\((\d+) available\)", availability_text)
        in_stock_count = int(stock_match.group(1)) if stock_match else None

        rating_classes = soup.select_one("p.star-rating")["class"]
        rating_word = [c for c in rating_classes if c != "star-rating"][0]
        rating = RATING_MAP.get(rating_word, 0)

        upc_row = soup.select_one("table.table.table-striped tr")
        upc = upc_row.select_one("td").get_text(strip=True) if upc_row else ""

        return Book(
            title=title,
            price_gbp=price,
            availability=availability_text,
            in_stock_count=in_stock_count,
            rating=rating,
            category=category,
            upc=upc,
            product_url=url,
        )
    except (AttributeError, IndexError, ValueError) as exc:
        logger.warning("Failed to parse %s: %s", url, exc)
        return None


def scrape_category(category_url: str, session: requests.Session, max_pages: Optional[int] = None) -> List[Book]:
    """Walk every paginated page in a category and scrape each book on it."""
    books: List[Book] = []
    page_url = category_url
    category_name = category_url.rstrip("/").split("/")[-2].rsplit("_", 1)[0].replace("-", " ").title()
    page_count = 0

    while page_url:
        soup = get_soup(page_url, session)
        if not soup:
            break

        book_urls = parse_book_listing_page(soup)
        logger.info("Category '%s' page %d: %d books found", category_name, page_count + 1, len(book_urls))

        for book_url in book_urls:
            book = parse_book_detail(book_url, category_name, session)
            if book:
                books.append(book)
            time.sleep(0.2)  # polite delay between requests

        page_count += 1
        if max_pages and page_count >= max_pages:
            break

        next_link = soup.select_one("li.next a")
        if next_link:
            page_url = page_url.rsplit("/", 1)[0] + "/" + next_link["href"]
        else:
            page_url = None

    return books


def save_to_csv(books: List[Book], output_path: str) -> None:
    if not books:
        logger.warning("No books to save.")
        return

    fieldnames = list(asdict(books[0]).keys())
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for book in books:
            writer.writerow(asdict(book))
    logger.info("Saved %d books to %s", len(books), output_path)


def main():
    parser = argparse.ArgumentParser(description="Scrape all books from books.toscrape.com")
    parser.add_argument("--output", default="books_data.csv", help="Output CSV file path")
    parser.add_argument("--max-pages", type=int, default=None, help="Limit pages per category (for quick test runs)")
    args = parser.parse_args()

    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0 (portfolio-sample-scraper)"})

    all_books: List[Book] = []
    categories = get_category_links(session)

    for cat_url in categories:
        all_books.extend(scrape_category(cat_url, session, max_pages=args.max_pages))

    save_to_csv(all_books, args.output)
    logger.info("Done. Total books scraped: %d", len(all_books))


if __name__ == "__main__":
    main()
