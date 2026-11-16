"""Execute the two reconstruction notebooks in fresh kernels, preserving outputs.

Install requirements.txt in .venv first. DATATHON_DATA selects the participant
CSV/ZIP. DATATHON_WORK_DIR may point to a larger scratch drive.
"""
from pathlib import Path
import os
import sys
import time

import nbformat
from nbclient import NotebookClient


def run(name: str):
    root = Path(__file__).resolve().parents[1]
    path = root / name
    notebook = nbformat.read(path, as_version=4)
    started = time.monotonic()

    def starting(cell, cell_index, **kwargs):
        if cell.cell_type == "code":
            first = next((s for s in cell.source.splitlines() if s.strip()), "")
            print(f"{name}: cell {cell_index}: {first[:90]}", flush=True)

    def finished(cell, cell_index, **kwargs):
        for output in cell.get("outputs", []):
            if output.output_type == "stream" and output.get("name") == "stdout":
                print(output.text[:700], flush=True)

    kernel = os.environ.get("DATATHON_KERNEL", "python3")
    client = NotebookClient(notebook, timeout=1800, kernel_name=kernel,
                            resources={"metadata": {"path": str(root)}},
                            on_cell_start=starting, on_cell_executed=finished)
    try:
        client.execute()
    except Exception:
        failure = Path(os.environ.get("DATATHON_WORK_DIR", "/tmp")) / f"failed_{name}"
        nbformat.write(notebook, failure)
        raise
    nbformat.validate(notebook)
    assert not any(o.output_type == "error" for c in notebook.cells for o in c.get("outputs", []))
    nbformat.write(notebook, path)
    print(f"PASS {name} ({time.monotonic()-started:.0f}s)", flush=True)


if __name__ == "__main__":
    for filename in sys.argv[1:] or ["final_rules_rebuild.ipynb", "amounts_rebuild_test.ipynb"]:
        run(filename)
