"""Build the judge ZIP with an explicit runtime file list and byte budget."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 5_000_000
RUNTIME = (
    "main.py", "synthetic_generator.py", "notebook_support.py",
    "generation_refinements.py", "population_refinements.py", "route_refinements.py",
    "three_bank_routes.py", "two_bank_currency.py", "payment_fidelity.py",
    "supported_fidelity.py", "additive_fidelity.py", "receiver_affiliations.py",
    "party_city_fidelity.py", "v8_fidelity.py", "v9_fidelity.py", "v10_fidelity.py",
    "endpoint_novelty.py", "party_text.py",
)


def build(model, output):
    files = {name: ROOT / name for name in RUNTIME}
    files["model.pkl"] = model
    sizes = {name: file.stat().st_size for name, file in files.items()}
    total = sum(sizes.values())
    if total > LIMIT:
        raise ValueError(
            f"{total:,} uncompressed bytes exceeds {LIMIT:,} "
            f"(parameters {sizes['model.pkl']:,}, code {total - sizes['model.pkl']:,})."
        )
    with ZipFile(output, "x", compression=ZIP_DEFLATED) as archive:
        for name, file in files.items():
            archive.writestr(name, file.read_bytes())
    print(f"{total:,} uncompressed bytes, SHA-256 {hashlib.sha256(output.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.model, args.output)
