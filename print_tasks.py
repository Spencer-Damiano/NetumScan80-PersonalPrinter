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

from core.checklist_receipt import ChecklistReceipt
from core.receipt import Receipt

SHEET_TAB    = "Tasks"
READY_STATUS = "Ready to print"
PRINTER_NAME = "POS-80"

# Maps the "Receipt type" cell value to a receipt factory.
# To add a new type, add an entry here.
_RECEIPT_BUILDERS = {
    "":     lambda name, desc, sub: Receipt(title=name, description=desc, printer_name=PRINTER_NAME, subtitle=sub),
    "Task": lambda name, desc, sub: Receipt(title=name, description=desc, printer_name=PRINTER_NAME, subtitle=sub),
    "List": lambda name, desc, sub: ChecklistReceipt(
        title=name,
        tasks=[line.strip() for line in desc.splitlines() if line.strip()],
        printer_name=PRINTER_NAME,
        subtitle=sub,
    ),
}


def _make_receipt(receipt_type: str, task_name: str, task_desc: str, subtitle: str):
    builder = _RECEIPT_BUILDERS.get(receipt_type)
    if builder is None:
        return None
    return builder(task_name or "(no title)", task_desc, subtitle)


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

    ready_rows: list of (sheet_row, task_name, task_desc, subtitle, receipt_type)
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
        i = hmap.get(col, -1)
        if i < 0 or i >= len(row):
            return ""
        return row[i].strip()

    result = []
    for sheet_row, row in enumerate(all_values[1:], start=2):
        if get(row, "Status") != READY_STATUS:
            continue
        task_name    = get(row, "Task name")[:48]
        task_desc    = get(row, "Task description")
        project      = get(row, "Project")
        sphere       = get(row, "Sphere")
        subtitle     = (f"{project} - {sphere}" if sphere else project)[:48]
        receipt_type = get(row, "Receipt type")
        result.append((sheet_row, task_name, task_desc, subtitle, receipt_type))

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

    printed = 0
    for sheet_row, task_name, task_desc, subtitle, receipt_type in rows:
        receipt = _make_receipt(receipt_type, task_name, task_desc, subtitle)
        if receipt is None:
            print(f"Warning: row {sheet_row} ({task_name!r}) has unknown receipt type {receipt_type!r} — skipped.")
            continue

        if args.dry_run:
            label = receipt_type or "Task"
            print(f"\n--- Row {sheet_row} [{label}]: {task_name!r} ---")
            print(receipt.preview())
        else:
            print(f"Printing row {sheet_row}: {task_name!r} … ", end="", flush=True)
            receipt.print()
            ws.update_cell(sheet_row, printed_col, today)
            print("done.")
        printed += 1

    suffix = "previewed (dry run)" if args.dry_run else "printed and marked."
    print(f"\n{printed} receipt(s) {suffix}")


if __name__ == "__main__":
    main()
