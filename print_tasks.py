"""
print_tasks.py — Print "Ready to print" tasks from Google Sheets to POS-80.

Usage:
    python print_tasks.py           # print and mark rows with today's date
    python print_tasks.py --dry-run # preview only — no printing, no sheet writes

Reads credentials from service_account.json and the spreadsheet ID from
sheet_id.txt (both gitignored).  Only the Printed column is ever written;
Status and Sphere are formula columns and are never touched.
"""

import argparse
import sys
from datetime import date
from pathlib import Path

import gspread

from core.receipt import Receipt

SHEET_TAB    = "Tasks"
READY_STATUS = "Ready to print"
PRINTER_NAME = "POS-80"


def _load_config():
    creds   = Path("service_account.json")
    id_file = Path("sheet_id.txt")
    if not creds.exists():
        sys.exit("Error: service_account.json not found in the project folder.")
    if not id_file.exists():
        sys.exit("Error: sheet_id.txt not found in the project folder.")
    return creds, id_file.read_text().strip()


def _parse_sheet(ws):
    """Return (printed_col_1based, ready_rows).

    ready_rows: list of (sheet_row, task_name, task_desc, subtitle)
    """
    all_values = ws.get_all_values()
    if len(all_values) < 2:
        return None, []

    hmap = {h.strip(): i for i, h in enumerate(all_values[0])}

    required = {"Task name", "Task description", "Project", "Status", "Printed", "Sphere"}
    missing = required - hmap.keys()
    if missing:
        sys.exit(f"Sheet is missing columns: {', '.join(sorted(missing))}")

    printed_col = hmap["Printed"] + 1  # gspread uses 1-based indices

    def get(row, col):
        i = hmap[col]
        return row[i].strip() if i < len(row) else ""

    result = []
    for sheet_row, row in enumerate(all_values[1:], start=2):
        if get(row, "Status") != READY_STATUS:
            continue
        task_name = get(row, "Task name")[:48]
        task_desc = get(row, "Task description")
        project   = get(row, "Project")
        sphere    = get(row, "Sphere")
        subtitle  = (f"{project} - {sphere}" if sphere else project)[:48]
        result.append((sheet_row, task_name, task_desc, subtitle))

    return printed_col, result


def main():
    parser = argparse.ArgumentParser(description="Print ready tasks to POS-80.")
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Preview receipts in the terminal without printing or updating the sheet.",
    )
    args = parser.parse_args()

    creds_path, sheet_id = _load_config()

    gc = gspread.service_account(filename=str(creds_path))
    ws = gc.open_by_key(sheet_id).worksheet(SHEET_TAB)

    printed_col, rows = _parse_sheet(ws)

    if not rows:
        print("No rows with Status = 'Ready to print'.")
        return

    print(f"Found {len(rows)} task(s) ready to print.")
    today = date.today().isoformat()

    for sheet_row, task_name, task_desc, subtitle in rows:
        receipt = Receipt(
            title=task_name or "(no title)",
            description=task_desc,
            printer_name=PRINTER_NAME,
            subtitle=subtitle,
        )

        if args.dry_run:
            print(f"\n--- Row {sheet_row}: {task_name!r} ---")
            print(receipt.preview())
        else:
            print(f"Printing row {sheet_row}: {task_name!r} … ", end="", flush=True)
            receipt.print()
            ws.update_cell(sheet_row, printed_col, today)
            print("done.")

    suffix = "previewed (dry run)" if args.dry_run else "printed and marked."
    print(f"\n{len(rows)} receipt(s) {suffix}")


if __name__ == "__main__":
    main()
