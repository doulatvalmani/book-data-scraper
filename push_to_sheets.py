"""
Push scraped CSV data into a Google Sheet.
---------------------------------------------
Reads books_data.csv and uploads it to a Google Sheet using a service account.

Setup:
    1. Create a Google Cloud project + enable Google Sheets API & Google Drive API.
    2. Create a Service Account, download its JSON key as `credentials.json`.
    3. Share your target Google Sheet with the service account's email
       (found inside credentials.json as "client_email"), giving it Editor access.
    4. pip install gspread google-auth

Usage:
    python push_to_sheets.py --csv books_data.csv --sheet-name "Book Scraper Output"
"""

import argparse
import csv
import logging

import gspread
from google.oauth2.service_account import Credentials

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def push_csv_to_sheet(csv_path: str, sheet_name: str, credentials_path: str = "credentials.json") -> None:
    creds = Credentials.from_service_account_file(credentials_path, scopes=SCOPES)
    client = gspread.authorize(creds)

    try:
        sheet = client.open(sheet_name).sheet1
        logger.info("Opened existing sheet '%s'", sheet_name)
    except gspread.SpreadsheetNotFound:
        spreadsheet = client.create(sheet_name)
        sheet = spreadsheet.sheet1
        logger.info("Created new sheet '%s'", sheet_name)

    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))

    sheet.clear()
    sheet.update(range_name="A1", values=rows)
    logger.info("Uploaded %d rows to Google Sheet '%s'", len(rows) - 1, sheet_name)


def main():
    parser = argparse.ArgumentParser(description="Push scraped CSV data to a Google Sheet")
    parser.add_argument("--csv", default="books_data.csv", help="Path to the CSV file to upload")
    parser.add_argument("--sheet-name", default="Book Scraper Output", help="Target Google Sheet name")
    parser.add_argument("--credentials", default="credentials.json", help="Path to service account JSON key")
    args = parser.parse_args()

    push_csv_to_sheet(args.csv, args.sheet_name, args.credentials)


if __name__ == "__main__":
    main()
