"""Checks of the submitted package as it runs: what it loads, what it calls, and its output on two machines.

    python scripts/package_run_report.py run UNPACKED_ZIP_FOLDER
    python scripts/package_run_report.py called UNPACKED_ZIP_FOLDER
    python scripts/package_run_report.py compare A/output.csv B/output.csv

`run` calls __main__() and prints the seconds, the SHA-256 of output.csv, and the libraries and package
modules loaded. `called` does the same run and prints, per file, the bytes of code in functions the run never
calls. `compare` prints, per column, the rows that differ between two outputs of the same seed.
"""
import ast
import hashlib
import json
import os
import sys
import time
from pathlib import Path


def run(folder, profile=None):
    os.chdir(folder)
    sys.path.insert(0, os.getcwd())
    if profile:
        sys.setprofile(profile)
    started = time.time()
    import main
    main.__main__()
    seconds = time.time() - started
    sys.setprofile(None)
    return seconds


def loaded():
    here = os.getcwd()
    files = {name: getattr(module, "__file__", None) for name, module in list(sys.modules.items())}
    libraries = sorted({name.split(".")[0] for name, file in files.items() if file and "site-packages" in file})
    package = sorted(name for name, file in files.items() if file and os.path.dirname(file) == here)
    return libraries, package


def report_run(folder):
    seconds = run(folder)
    libraries, package = loaded()
    import pandas as pd
    frame = pd.read_csv("output.csv", dtype=str, keep_default_na=False)
    print(json.dumps({
        "seconds": round(seconds, 1),
        "output_sha256": hashlib.sha256(Path("output.csv").read_bytes()).hexdigest(),
        "rows": len(frame), "columns": len(frame.columns), "identical_rows": int(frame.duplicated().sum()),
        "libraries_loaded": libraries, "package_modules_loaded": package,
    }, indent=1))


def report_called(folder):
    called = set()
    root = str(Path(folder).resolve())

    def profile(frame, event, arg):
        if event == "call" and frame.f_code.co_filename.startswith(root):
            code = frame.f_code
            called.add((os.path.basename(code.co_filename), code.co_name, code.co_firstlineno))

    run(folder, profile)
    result, total, unused_total = {}, 0, 0
    for path in sorted(Path(".").glob("*.py")):
        source = path.read_text()
        lines = source.splitlines(keepends=True)
        unused = []

        def visit(node):
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    first = min([d.lineno for d in child.decorator_list] + [child.lineno])
                    if not any(f == path.name and n == child.name and first <= line <= child.lineno for f, n, line in called):
                        unused.append((child.name, len("".join(lines[first - 1:child.end_lineno]).encode())))
                        continue
                visit(child)

        visit(ast.parse(source))
        size, never = len(source.encode()), sum(b for _, b in unused)
        total, unused_total = total + size, unused_total + never
        result[path.name] = {"bytes": size, "bytes_in_functions_never_called": never,
                             "functions_never_called": [name for name, _ in unused]}
    print(json.dumps({"code_bytes": total, "bytes_in_functions_never_called": unused_total,
                      "share_never_called": round(unused_total / total, 4), "files": result}, indent=1))


def compare(a, b):
    import pandas as pd
    left = pd.read_csv(a, dtype=str, keep_default_na=False)
    right = pd.read_csv(b, dtype=str, keep_default_na=False)
    assert list(left.columns) == list(right.columns) and len(left) == len(right)
    differ = {column: int((left[column] != right[column]).sum()) for column in left.columns}
    any_column = int((left != right).any(axis=1).sum())
    print(json.dumps({"rows": len(left), "rows_that_differ": any_column,
                      "rows_that_differ_by_column": {c: n for c, n in differ.items() if n}}, indent=1))


if __name__ == "__main__":
    command, *arguments = sys.argv[1:]
    {"run": report_run, "called": report_called, "compare": compare}[command](*arguments)
