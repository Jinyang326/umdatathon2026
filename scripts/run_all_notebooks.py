"""Fresh-kernel audit of all notebooks in a prepared isolated checkout.

Run with the pinned requirements and DATATHON_KERNEL. PIP_CONSTRAINT should point
to requirements-lock.txt so legacy %pip cells retain the tested environment.
Raw-data links and TMPDIR must be prepared separately. Results stay in the
isolated checkout until reviewed; this script never commits or publishes them.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import time
import traceback

import nbformat
from nbclient import NotebookClient


BOOTSTRAP = '''%matplotlib inline
import duckdb as _audit_duckdb
_audit_connect = _audit_duckdb.connect
def _audit_bounded_connect(*args, **kwargs):
    config = dict(kwargs.pop("config", {}) or {})
    config.setdefault("memory_limit", "2GB")
    config.setdefault("threads", "4")
    return _audit_connect(*args, config=config, **kwargs)
_audit_duckdb.connect = _audit_bounded_connect
'''


def source_hash(notebook):
    cells = [{"cell_type": c.cell_type, "source": c.source} for c in notebook.cells]
    return hashlib.sha256(json.dumps(cells, sort_keys=True).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, help="Separate evidence directory for a retry batch")
    parser.add_argument("workspace", type=Path)
    parser.add_argument("notebooks", nargs="*")
    args = parser.parse_args()
    root = args.workspace.resolve()
    evidence = (args.evidence_dir or root / "rerun_evidence").resolve()
    evidence.mkdir(exist_ok=True)
    order = ["read_data.ipynb", "R009_R010_format_followup.ipynb"]
    order += sorted(p.name for p in root.glob("R*.ipynb") if p.name not in order)
    order += ["rival_tests_and_column_sweep.ipynb", "amounts_rebuild_test.ipynb", "final_rules_rebuild.ipynb", "standalone_regeneration.ipynb"]
    expected={p.name for p in root.glob('*.ipynb') if not p.name.startswith('._')}
    missing=expected-set(order)
    if missing:raise ValueError(f'Add notebook dependencies to the audit order: {sorted(missing)}')
    if not args.notebooks and set(order)!=expected:raise ValueError('The default audit inventory does not match the workspace')
    order = args.notebooks or order
    report_path = evidence / "execution_report.json"
    report = {
        "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip(),
        "python": platform.python_version(),
        "packages": {p: importlib.metadata.version(p) for p in
                     ["numpy", "pandas", "matplotlib", "duckdb", "scipy", "nbclient", "ipykernel"]},
        "bootstrap": BOOTSTRAP,
        "bootstrap_scope": "Inline plotting and resource limits only; original source cells unchanged",
        "pip_constraint": os.environ.get("PIP_CONSTRAINT"),
        "profile_memory_override": os.environ.get("DATATHON_PROFILE_MEMORY"),
        "runs": [],
    }
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    for name in order:
        path = root / name
        notebook = nbformat.read(path, as_version=4)
        original_hash = source_hash(notebook)
        code_cells = sum(c.cell_type == "code" for c in notebook.cells)
        original_outputs = [{"cell": i, "outputs": c.get("outputs", [])}
                            for i, c in enumerate(notebook.cells) if c.cell_type == "code"]
        baseline = evidence / "baseline"
        baseline.mkdir(exist_ok=True)
        (baseline / f"{name}.json").write_text(json.dumps(original_outputs))
        notebook.cells.insert(0, nbformat.v4.new_code_cell(BOOTSTRAP))
        start = time.monotonic()
        current_cell = [-1]
        print(f"START {name} ({code_cells} original code cells)", flush=True)

        def starting(cell, cell_index, **kwargs):
            current_cell[0] = cell_index - 1
            if cell.cell_type == "code":
                print(f"  {name}: cell {cell_index-1}", flush=True)

        client = NotebookClient(
            notebook, timeout=3600, kernel_name=os.environ.get("DATATHON_KERNEL", "python3"),
            resources={"metadata": {"path": str(root)}}, on_cell_start=starting)
        result = {"notebook": name, "source_sha256": original_hash, "code_cells": code_cells}
        try:
            client.execute()
            notebook.cells.pop(0)
            assert source_hash(notebook) == original_hash, "Original source cells changed"
            nbformat.validate(notebook)
            assert not any(o.output_type == "error" for c in notebook.cells for o in c.get("outputs", []))
            nbformat.write(notebook, path)
            result["status"] = "passed"
        except Exception as exc:
            if notebook.cells and notebook.cells[0].source == BOOTSTRAP:
                notebook.cells.pop(0)
            nbformat.write(notebook, evidence / f"failed_{name}")
            (evidence / f"{name}.traceback.txt").write_text(traceback.format_exc())
            result.update(status="failed", cell=current_cell[0], error_type=type(exc).__name__,
                          error=str(exc)[-2000:])
        result["seconds"] = round(time.monotonic()-start, 1)
        report["runs"].append(result)
        report_path.write_text(json.dumps(report, indent=2) + "\n")
        print(f"{result['status'].upper()} {name} ({result['seconds']}s)", flush=True)
    failed = [r["notebook"] for r in report["runs"] if r["status"] != "passed"]
    print(f"FINISHED {len(report['runs'])} notebooks; {len(failed)} failures", flush=True)
    raise SystemExit(bool(failed))


if __name__ == "__main__":
    main()
