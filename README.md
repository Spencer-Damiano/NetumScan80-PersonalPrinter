# 🧾 Receipt Printer Task Manager

> Work in progress. Goal is a simple one-stop solution to print tasks and agendas to a thermal receipt printer — something physical instead of another screen notification.

Inspired by [CodingWithLewis/ReceiptPrinterAgent](https://github.com/CodingWithLewis/ReceiptPrinterAgent)

---

## Hardware

NetumScan NS8360 80mm POS Thermal Receipt Printer

## Driver

Download from [netumscan.com/pages/software-drivers](https://netumscan.com/pages/software-drivers) under **Thermal Printers 80mm** and follow the instructions there.

> The manual links to `www.cnfujun.com/d/33` — skip it, it's unreliable.

---

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

---

## Project structure

```
receipt-printer/
├── core/
│   ├── receipt.py        # ESC/POS text renderer
│   └── html_receipt.py   # HTML → PNG renderer
├── tests/
│   ├── usb_test.py        # Smoke test — USB connection
│   ├── network_test.py    # Smoke test — Ethernet connection
│   ├── square_grid_test.py# Geometry / line-spacing calibration
│   ├── char_limit.py      # Marked lorem ruler for char-limit testing
│   ├── print_preview.py   # Preview receipts in browser / image viewer
│   ├── print_one.py       # Print a single receipt
│   └── print_all.py       # Print the full test suite
├── print_tasks.py         # Print ready tasks from Google Sheets
├── Einstein Board — Task Record - Tasks.csv     # Reference: Tasks tab layout
└── Einstein Board — Task Record - Projects.csv  # Reference: Projects tab layout
```

---

## Usage

### Text receipt (ESC/POS)

```python
from core.receipt import Receipt

r = Receipt(
    title="Buy Groceries",
    description="Pick up milk, eggs, bread, and coffee before 6pm.",
    priority=1,   # 0 Future  1 Low  2 Medium  3 High
)

print(r.preview())  # inspect in terminal
r.print()           # send to printer
```

### HTML → PNG receipt

```python
from core.html_receipt import render_png

render_png("Fix Login Bug", "Check the token validation logic.", priority=3, path="out.png")
```

### Print tasks from Google Sheets

`print_tasks.py` reads the **Tasks** tab of a Google Sheet, prints every row
whose **Status** is `Ready to print`, and writes today's date to that row's
**Printed** column.

```bash
python print_tasks.py --dry-run  # preview in terminal, nothing printed
python print_tasks.py            # print and mark rows as printed
```

#### Google Sheets setup

1. Go to [Google Cloud Console](https://console.cloud.google.com) → **APIs & Services** → enable the **Google Sheets API**.
2. Go to **IAM & Admin** → **Service Accounts** → create a service account (no IAM roles needed).
3. On the service account → **Keys** tab → **Add Key** → **Create new key** → **JSON**. Save the downloaded file as `service_account.json` in the project root.
4. Share your Google Sheet with the service account's email address (`name@project-id.iam.gserviceaccount.com`) and give it **Editor** access.
5. Copy the sheet ID from the URL (`docs.google.com/spreadsheets/d/**THIS_PART**/edit`) and save it as a single line in `sheet_id.txt`.

Both files are gitignored — never commit them.

#### Sheet structure

The script reads columns by header name. See the CSV files in the project root for the expected layout of each tab.

**Tasks tab** (`Einstein Board — Task Record - Tasks.csv`):

| Column | Notes |
|---|---|
| Task name | Printed as the receipt title (truncated to 48 chars) |
| Task description | Printed as the receipt body |
| Project | Printed under the title, combined with Sphere |
| Status | Formula — `Ready to print` triggers printing |
| Added | Date added |
| Printed | Script writes today's date here after printing |
| Finished | Date finished |
| Sphere | Formula — appended to Project on the receipt (`Project - Sphere`) |
| Receipt type | `Task` or blank → standard receipt; `List` → checklist receipt (each non-empty line in Task description becomes one bullet item) |

**Projects tab** (`Einstein Board — Task Record - Projects.csv`):

| Column | Notes |
|---|---|
| Project | Project name, referenced by the Tasks tab |
| Sphere | Category or area (e.g. Work, Personal) |
| State | Active / Inactive |
| Deliverable | Description of the end goal |
| Started / Ended | Project dates |
| Check | Formula |

---

### Ethernet (coming later)

The NS8360 has an Ethernet port. Once on your network, any device can print to it over TCP port 9100.

```python
from escpos.printer import Network

p = Network("192.168.1.x", profile="NT-80-V-UL")  # ← your printer's IP
p.text("Hello from the network!\n")
p.cut()
```