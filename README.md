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

Initial data quality checks have been completed on all 10,000,000 records.

The notebook `read_data.ipynb` checks dataset structure, blank values, numeric
values, timestamps, selected categories, surrounding spaces in checked fields,
and agreement between path gaps and continuity flags.
No cleaning is indicated by the checks completed so far. The original data
has not been modified.

Individual studies now support scoped structural and statistical rules. The final
reconstruction reports accuracy, coverage, baselines, exceptions and unresolved
mechanisms separately; it does not claim the complete generator is recovered.

Start with `final_rules_rebuild.ipynb` and `amounts_rebuild_test.ipynb`.
Both use `notebook_support.py` and export aggregate evidence. See
[RECONSTRUCTION.md](RECONSTRUCTION.md) for the reproducible run, output definitions
and validation conditions. Jinyang's completed R009/R010 formatting refinements
retain **Supported / High within their explicit scopes**.

## Project Structure

```text
umdatathon2026/
├── .gitignore
├── README.md
├── requirements.txt
├── read_data.ipynb
└── data/
    └── raw/
        └── swift_umdac_datathon_2026_fictitious_payment_data.zip
```

The repository also contains the R001–R020 studies, the R009/R010 formatting
follow-up, the combined amount reconstruction, the final reconstruction and
aggregate charts/results under `outputs/`. See `reviews/RULE_NUMBERS.md` for the
16 November renumbering; dated reviews retain their original IDs.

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

The reconstruction notebooks also accept `DATATHON_DATA` pointing to the official
CSV or ZIP. Set `DATATHON_WORK_DIR` to a scratch drive if necessary. Their shared
loader fingerprints the source and verifies ZIP caches instead of silently using
an old temporary CSV. Start those notebooks at the repository root.

## Environment Setup

Open a terminal in the project directory.

### macOS / Linux

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the pinned dependencies (the reconstruction run is tested with Python 3.14.0rc2):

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

### Jupyter Notebooks

Install JupyterLab in the project environment if it is not already available:

```bash
python -m pip install jupyterlab ipykernel
```

On Windows PowerShell, use `.\.venv\Scripts\python.exe` in place of `python`.

From the project folder, launch JupyterLab:

```bash
python -m jupyter lab
```

Alternatively, open the notebooks in VS Code with its Jupyter extension and
select the project's `.venv` Python environment as the kernel.

1. Open `read_data.ipynb` to inspect the full dataset.
2. Run each code cell in order with **Shift+Enter**, waiting for it to finish.
3. After running the setup cell in section 1, sections 4–5 can be run
   independently of the earlier blank-value scan.

The notebook reads every record in batches of 100,000. It reports:

- Total records, total columns, and blank counts and percentages.
- Numeric parsing failures, nonfinite values, negative values, and fractional counts.
- Numeric ranges and the timestamp range in UTC.
- Party types, continuity flags, routing categories, and anomaly labels.
- Surrounding spaces in the checked numeric and categorical fields.
- Disagreements between continuity flags and `...` in the route.

Zero currency conversions are valid and require no cleaning.
The anomaly label `CUSTOMER_RECALL` is present but not defined in the handout;
its meaning should be clarified with the mentor.

The initial audit does not establish that every record is correct. Later rule
notebooks investigate duplicate groups and account/text consistency; their scopes
and exclusions are documented separately. Large values, repeated payments and
anomaly labels are retained. Source data is not modified.

The project now uses notebooks in place of the original Python script.
Summary outputs can be retained to document findings. Review outputs before
committing to avoid including raw record previews unintentionally.

## Team Workflow

- Share code and documentation through this repository.
- Keep raw datasets on each team member's own computer.
- Use consistent project-relative paths.
- Check staged changes before committing.
- Document the evidence behind each finding.
- Distinguish observations, proposed rules, and economic interpretations.
- Review important findings with another team member.
