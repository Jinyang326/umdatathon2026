"""Write one million payments per seed from a package ZIP, outside a container.

    python scripts/run_package_seeds.py PACKAGE.zip|PACKAGE_FOLDER FOLDER SEED [SEED ...] [--without TABLE ...]

Unpacks the ZIP into FOLDER/package and writes FOLDER/output-SEED.csv for each seed, with the package's own
write_csv and model, so that a candidate and the submitted package can be compared on the same machine.
"""
import hashlib
import pickle
import sys
import time
import zipfile
from pathlib import Path

arguments = sys.argv[1:]
without = []
if "--without" in arguments:
    # Tables left out of the model for these runs, for example v7_duration for durations before calibration.
    at = arguments.index("--without")
    without = arguments[at + 1:]
    arguments = arguments[:at]
package, folder, *seeds = arguments
root = Path(folder).resolve()
code = root / "package"
if Path(package).is_dir():
    # A folder holding the package files, for a candidate that is not zipped yet.
    code = Path(package).resolve()
else:
    code.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(package) as archive:
        archive.extractall(code)
sys.path.insert(0, str(code))
import main  # noqa: E402

with (code / "model.pkl").open("rb") as stream:
    model = pickle.load(stream)
for table in without:
    del model[table]
for seed in seeds:
    started = time.time()
    output = root / f"output-{seed}.csv"
    main.write_csv(model, output, seed=int(seed))
    print(seed, f"{time.time() - started:.1f} seconds", hashlib.sha256(output.read_bytes()).hexdigest())
