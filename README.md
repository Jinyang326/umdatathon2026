# UMDAC Datathon 2026 — Swift Payment Analysis

## Project Overview

This project investigates a synthetic cross-border payment dataset
provided for the UMDAC Datathon 2026.

Our objective is to reconstruct the business rules and relationships
used to generate the data, support our findings with evidence,
and explain the economic behaviour these rules may represent.

The dataset is artificial and does not represent actual Swift
payment transactions or real-world market distributions.

## Analysis Goals

We aim to investigate:

- Payment amounts, currencies, and transaction timing.
- Differences between business and consumer payments.
- Bank routing, currency conversions, and payment duration.
- Account relationships and party-detail patterns.
- Anomaly types and their underlying mechanisms.

For each proposed rule, we will document its scope, supporting
evidence, exceptions, and limitations.

## Competition Deliverables

The preliminary-round submission consists of:

- A dashboard PDF presenting rules and supporting charts,
  organised by feature group.
- A presentation PDF explaining the main findings,
  analytical methods, and economic interpretations.

## Current Status

The project is in the initial data inspection stage.

The available script, `read_data.py`, loads a small preview
and displays the dataset structure.

Business rules have not yet been validated.

## Project Structure

```text
umdatathon2026/
├── .gitignore
├── README.md
├── requirements.txt
├── read_data.py
└── data/
    └── raw/
        └── swift_umdac_datathon_2026_fictitious_payment_data.zip
```

Additional analysis scripts and documentation will be introduced
as the project develops.

## Dataset Setup

Each team member must obtain the official dataset separately.

Place the inner dataset ZIP at:

```text
data/raw/swift_umdac_datathon_2026_fictitious_payment_data.zip
```

This ZIP must contain a single CSV file. Do not use the outer archive
containing both competition documents and the dataset ZIP.

Raw data is excluded from Git through `.gitignore`.
Keep the original dataset unchanged.

Scripts use project-relative paths, so each team member can store
the project in a different location on their computer.

## Environment Setup

Open a terminal in the project directory.

### macOS / Linux

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

### Windows PowerShell

Create a virtual environment:

```powershell
py -m venv .venv
```

Install dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Running the Project

### Initial Data Inspection

On macOS / Linux, with the virtual environment activated:

```bash
python read_data.py
```

On Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe read_data.py
```

The script displays:

- The number of loaded records and columns.
- All column names.
- A preview of selected fields.

It reads only the first 1,000 records to verify that data loading works.
This preview should not be used to draw conclusions about the full dataset.

Further analysis commands will be documented here when available.

## Team Workflow

- Share code and documentation through this repository.
- Keep raw datasets on each team member's own computer.
- Use consistent project-relative paths.
- Check staged changes before committing.
- Document the evidence behind each finding.
- Distinguish observations, proposed rules, and economic interpretations.
- Review important findings with another team member.