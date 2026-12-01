"""Build the judge ZIP with an explicit runtime file list and byte budget."""
import argparse
import hashlib
import pickle
import stat
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DATE_TIME = (2026, 12, 2, 0, 0, 0)   # fixed, so the same files give the same ZIP
LIMIT = 5_000_000
RUNTIME = (
    "main.py", "synthetic_generator.py", "notebook_support.py",
    "generation_refinements.py", "route_refinements.py",
    "three_bank_routes.py", "two_bank_currency.py", "payment_fidelity.py",
    "additive_fidelity.py", "party_city_fidelity.py", "weekly_targets_and_scam_routes.py",
    "romance_first_payment.py", "endpoint_novelty.py", "party_text.py",
)
# Modules the generator imports only when the model carries these tables. The 5 MB model leaves the tables out,
# so the modules stay out of the ZIP; a model that carries any of them cannot be packaged without its module.
LEFT_OUT = {
    "population_refinements.py": ("calendar_v3", "global_sender", "global_receiver"),
    "supported_fidelity.py": ("supported_routes",),
    "receiver_affiliations.py": ("affiliation_fit",),
    "scam_senders.py": ("v9_fit",),
}
# Modules that go into the ZIP only when the model carries their table.
WITH_TABLE = {"bank_network.py": ("bank_network",)}


def build(model, output):
    with open(model, "rb") as stream:
        tables = set(pickle.load(stream))
    needed = {module: sorted(tables & set(keys)) for module, keys in LEFT_OUT.items() if tables & set(keys)}
    if needed:
        raise ValueError(f"The model needs modules that are left out of the ZIP: {needed}")
    files = {name: ROOT / name for name in RUNTIME}
    files.update({module: ROOT / module for module, keys in WITH_TABLE.items() if tables & set(keys)})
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
            # Readable by everyone (rw-r--r--), so the package still opens when it is unpacked by one user and run by
            # another; ZipFile.writestr with a bare name stores rw------- instead.
            entry = ZipInfo(name, date_time=DATE_TIME)
            entry.create_system = 3
            entry.external_attr = (stat.S_IFREG | 0o644) << 16
            entry.compress_type = ZIP_DEFLATED
            archive.writestr(entry, file.read_bytes())
    print(f"{total:,} uncompressed bytes, SHA-256 {hashlib.sha256(output.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.model, args.output)
