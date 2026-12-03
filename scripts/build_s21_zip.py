"""ZIP of the s21 package: python scripts/build_s21_zip.py SOURCE_DIR OUT.zip

The 17 files in a fixed order, deflate level 9, mode 0644, one fixed timestamp, so that the same files give the
same ZIP. SOURCE_DIR holds the 16 root .py files of this repository and model.pkl of the package.
"""
import hashlib
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

FILES = ("account_swap.py", "additive_fidelity.py", "bank_network.py", "endpoint_novelty.py", "generation_refinements.py",
         "main.py", "model.pkl", "notebook_support.py", "party_city_fidelity.py", "party_text.py", "payment_fidelity.py",
         "romance_first_payment.py", "route_refinements.py", "synthetic_generator.py", "three_bank_routes.py",
         "two_bank_currency.py", "weekly_targets_and_scam_routes.py")
DATE = (2026, 12, 2, 0, 0, 0)
LIMIT = 5_000_000


def build(source, target):
    total = 0
    with ZipFile(target, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name in FILES:
            data = (source / name).read_bytes()
            total += len(data)
            info = ZipInfo(filename=name, date_time=DATE)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, data, compress_type=ZIP_DEFLATED)
    assert total <= LIMIT, f"{total:,} bytes uncompressed is over the limit of {LIMIT:,}"
    return {"files": len(FILES), "uncompressed_bytes": total, "zip_bytes": target.stat().st_size,
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}


if __name__ == "__main__":
    print(build(Path(sys.argv[1]), Path(sys.argv[2])))
