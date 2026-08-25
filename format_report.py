"""
Format scraped book data into a polished, client-ready Excel file.
----------------------------------------------------------------------
Takes the raw books_data.csv produced by scrape_books.py and turns it into
a formatted .xlsx with: bold header, frozen header row, AutoFilter, currency
formatting on price, color-scale conditional formatting on rating,
auto-fit column widths, and a summary tab (books + avg price per category).

Usage:
    python format_report.py --csv books_data.csv --output books_report.xlsx
"""

import argparse

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.worksheet.table import Table, TableStyleInfo


def build_report(csv_path: str, output_path: str) -> None:
    df = pd.read_csv(csv_path)

    wb = Workbook()

    # ---------- Sheet 1: All Books ----------
    ws = wb.active
    ws.title = "All Books"

    headers = list(df.columns)
    ws.append(headers)

    header_font = Font(name="Arial", bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in df.itertuples(index=False):
        ws.append(list(row))

    # Body font
    body_font = Font(name="Arial")
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=ws.max_column):
        for cell in row:
            cell.font = body_font

    # Freeze header row
    ws.freeze_panes = "A2"

    # AutoFilter across the full data range
    last_col_letter = get_column_letter(ws.max_column)
    data_range = f"A1:{last_col_letter}{ws.max_row}"
    ws.auto_filter.ref = data_range

    # Excel Table styling (adds banded rows + filter dropdowns natively)
    table = Table(displayName="BooksTable", ref=data_range)
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2", showRowStripes=True, showFirstColumn=False
    )
    ws.add_table(table)

    # Currency formatting on price column
    price_col_idx = headers.index("price_gbp") + 1
    price_col_letter = get_column_letter(price_col_idx)
    for row_num in range(2, ws.max_row + 1):
        ws.cell(row=row_num, column=price_col_idx).number_format = '"\u00a3"#,##0.00'

    # Color-scale conditional formatting on rating (red=low, green=high)
    rating_col_idx = headers.index("rating") + 1
    rating_col_letter = get_column_letter(rating_col_idx)
    rating_range = f"{rating_col_letter}2:{rating_col_letter}{ws.max_row}"
    color_rule = ColorScaleRule(
        start_type="min", start_color="F8696B",
        mid_type="percentile", mid_value=50, mid_color="FFEB84",
        end_type="max", end_color="63BE7B",
    )
    ws.conditional_formatting.add(rating_range, color_rule)

    # Auto-fit column widths (approximate, based on content length)
    for col_idx, header in enumerate(headers, start=1):
        col_letter = get_column_letter(col_idx)
        max_len = max(
            [len(str(header))] + [len(str(v)) for v in df[header].astype(str).tolist()]
        )
        ws.column_dimensions[col_letter].width = min(max_len + 3, 60)

    # ---------- Sheet 2: Summary by Category ----------
    ws2 = wb.create_sheet("Summary by Category")
    summary = (
        df.groupby("category")
        .agg(book_count=("title", "count"), avg_price_gbp=("price_gbp", "mean"), avg_rating=("rating", "mean"))
        .reset_index()
        .sort_values("book_count", ascending=False)
    )

    summary_headers = ["Category", "Book Count", "Avg Price (GBP)", "Avg Rating"]
    ws2.append(summary_headers)
    for col_idx in range(1, len(summary_headers) + 1):
        cell = ws2.cell(row=1, column=col_idx)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for row in summary.itertuples(index=False):
        ws2.append([row.category, row.book_count, round(row.avg_price_gbp, 2), round(row.avg_rating, 2)])

    for row_num in range(2, ws2.max_row + 1):
        ws2.cell(row=row_num, column=3).number_format = '"\u00a3"#,##0.00'
        for c in range(1, 5):
            ws2.cell(row=row_num, column=c).font = body_font

    ws2.freeze_panes = "A2"
    summary_range = f"A1:D{ws2.max_row}"
    ws2.auto_filter.ref = summary_range
    table2 = Table(displayName="SummaryTable", ref=summary_range)
    table2.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    ws2.add_table(table2)

    for col_idx, header in enumerate(summary_headers, start=1):
        col_letter = get_column_letter(col_idx)
        ws2.column_dimensions[col_letter].width = 20

    wb.save(output_path)
    print(f"Saved formatted report to {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Convert scraped book CSV into a formatted Excel report")
    parser.add_argument("--csv", default="books_data.csv", help="Path to the raw scraped CSV")
    parser.add_argument("--output", default="books_report.xlsx", help="Output formatted .xlsx path")
    args = parser.parse_args()

    build_report(args.csv, args.output)


if __name__ == "__main__":
    main()
