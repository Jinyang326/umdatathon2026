"""Deterministically build the submission ZIP: the runtime files listed below and model.pkl, mode 0644, fixed timestamps, 5 MB budget.

    python scripts/build_s18_zip.py SOURCE_DIR OUTPUT.zip

SOURCE_DIR holds the .py files of the repository root and model.pkl. Written for candidate e1841de4 on 3 December 2026
and used for s18."""
import argparse
import hashlib
import pickle
import stat
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

DATE_TIME = (2026, 12, 2, 0, 0, 0)
LIMIT = 5_000_000
RUNTIME = (
    "main.py",
    "synthetic_generator.py",
    "notebook_support.py",
    "generation_refinements.py",
    "route_refinements.py",
    "three_bank_routes.py",
    "two_bank_currency.py",
    "payment_fidelity.py",
    "additive_fidelity.py",
    "party_city_fidelity.py",
    "weekly_targets_and_scam_routes.py",
    "romance_first_payment.py",
    "endpoint_novelty.py",
    "party_text.py",
    "account_swap.py",
)
LEFT_OUT = {
    "population_refinements.py": ("calendar_v3", "global_sender", "global_receiver"),
    "supported_fidelity.py": ("supported_routes",),
    "receiver_affiliations.py": ("affiliation_fit",),
    "scam_senders.py": ("v9_fit",),
}
WITH_TABLE = {"bank_network.py": ("bank_network",)}


def build(source_dir: Path, output: Path) -> dict:
    sys.path.insert(0, str(source_dir))
    model_path = source_dir / "model.pkl"
    with model_path.open("rb") as stream:
        tables = set(pickle.load(stream))
    needed = {mod: sorted(tables & set(keys)) for mod, keys in LEFT_OUT.items() if tables & set(keys)}
    if needed:
        raise ValueError(f"Model requires left-out modules: {needed}")

    files = {name: source_dir / name for name in RUNTIME}
    files.update({mod: source_dir / mod for mod, keys in WITH_TABLE.items() if tables & set(keys)})
    files["model.pkl"] = model_path

    missing = [name for name, path in files.items() if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Missing required runtime files: {missing}")

    sizes = {name: path.stat().st_size for name, path in files.items()}
    total = sum(sizes.values())
    if total > LIMIT:
        raise ValueError(
            f"{total:,} uncompressed bytes exceeds {LIMIT:,} "
            f"(model {sizes['model.pkl']:,}, code {total - sizes['model.pkl']:,})."
        )

    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()

    with ZipFile(output, "x", compression=ZIP_DEFLATED) as archive:
        for name in sorted(files):
            path = files[name]
            entry = ZipInfo(name, date_time=DATE_TIME)
            entry.create_system = 3
            entry.external_attr = (stat.S_IFREG | 0o644) << 16
            entry.compress_type = ZIP_DEFLATED
            archive.writestr(entry, path.read_bytes())

    zip_bytes = output.read_bytes()
    sha256 = hashlib.sha256(zip_bytes).hexdigest()
    info = {
        "output": str(output),
        "files": len(files),
        "uncompressed_bytes": total,
        "code_bytes": total - sizes["model.pkl"],
        "model_bytes": sizes["model.pkl"],
        "free_bytes": LIMIT - total,
        "compressed_bytes": len(zip_bytes),
        "zip_sha256": sha256,
        "file_sizes": {k: sizes[k] for k in sorted(sizes)},
    }
    print(
        f"Built {output.name}: {len(files)} files, {total:,} uncompressed B "
        f"(code {info['code_bytes']:,} + model {info['model_bytes']:,}, {info['free_bytes']:,} B free), "
        f"{len(zip_bytes):,} compressed B, SHA-256 {sha256}"
    )
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.source_dir, args.output)
