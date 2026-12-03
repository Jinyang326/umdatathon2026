"""Competition entry point. The package ships with a locally fitted model.pkl."""
import csv
import pickle
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

# The judging sandbox lets the run read the code and reference data and write output.csv, nothing else:
# no __pycache__, no temporary file, no other path.
sys.dont_write_bytecode = True

# The other modules sit next to this file; a caller that loads main.py by its path may not put this folder on sys.path.
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from account_swap import change_account_line, plan_account_swaps  # noqa: E402
from synthetic_generator import COLUMNS, PaymentGenerator, rendered_select  # noqa: E402

OUTPUT_COLUMNS = tuple(column for column in COLUMNS if column != "DISCLAIMER")
FINAL_ROWS = 1_000_000
FINAL_SEED = 2026
CHUNK_ROWS = 100_000


def final_select(variable_layout, whole="INTEGER", direct_text=False):
    """The research export, with durations written as whole seconds as in the Swift file (34, never 34.0).

    A reader that takes its column types from the Swift file reads TOTAL_DURATION as an integer, so 34.0 does not parse."""
    select = rendered_select(variable_layout, direct_text)
    if "dur AS TOTAL_DURATION" not in select:
        raise ValueError("The export no longer names the duration column as expected")
    return select.replace("dur AS TOTAL_DURATION", f"CAST(dur AS {whole}) AS TOTAL_DURATION")


def write_csv(model, output, *, rows=FINAL_ROWS, seed=FINAL_SEED, chunk_size=CHUNK_ROWS):
    """Render bounded batches through the same SQL as the research export, straight into output.csv."""
    overrides = plan_account_swaps(model, rows, seed, chunk_size) if "account_swap_s16" in model else None
    generator = PaymentGenerator(model, seed, rows)
    if overrides is not None:
        if isinstance(overrides, tuple):
            generator.row_rid_overrides = overrides
            mapping = {}
        else:
            mapping = overrides
    else:
        mapping = {}
    select = final_select("v7_text" in model, direct_text="party_text" in model).replace("chr(10)", "char(10)")
    query = f"SELECT {', '.join(OUTPUT_COLUMNS)} FROM ({select}) ORDER BY EPOCH_SECONDS"
    with (
        closing(sqlite3.connect(":memory:")) as connection,
        open(output, "w", encoding="utf-8", newline="") as stream,
    ):
        connection.execute("PRAGMA temp_store = MEMORY")  # sorting stays in memory: SQLite asks for no temporary file
        writer = csv.writer(stream)
        writer.writerow(OUTPUT_COLUMNS)
        for offset in range(0, rows, chunk_size):
            frame = generator.chunk(min(chunk_size, rows - offset), offset)
            if mapping:
                replacements = frame["racc"].map(mapping)
                changed = replacements.notna()
                if changed.any():
                    if "rdetails" in frame.columns:
                        frame.loc[changed, "rdetails"] = [
                            change_account_line(details, old, new)
                            for details, old, new in zip(
                                frame.loc[changed, "rdetails"], frame.loc[changed, "racc"], replacements[changed]
                            )
                        ]
                    frame.loc[changed, "racc"] = replacements[changed]
            fields = ", ".join(f'"{name}"' for name in frame.columns)
            binds = ", ".join("?" for _ in frame.columns)
            connection.execute(f"CREATE TABLE IF NOT EXISTS chunk_frame ({fields})")
            connection.executemany(
                f"INSERT INTO chunk_frame VALUES ({binds})",
                frame.itertuples(index=False, name=None),
            )
            writer.writerows(connection.execute(query))
            connection.execute("DELETE FROM chunk_frame")
            connection.commit()


def __main__():
    root = ROOT
    # This file is produced locally by the team's fit, then bundled with the source.
    with (root / "model.pkl").open("rb") as stream:
        model = pickle.load(stream)
    if model["version"] != 10:
        raise ValueError("model.pkl does not match this package.")
    write_csv(model, root / "output.csv")


# The same entry point under the usual name, for a caller that looks for main().
main = __main__


if __name__ == "__main__":
    __main__()
