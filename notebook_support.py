"""Shared, auditable calculations for the final and amount reconstruction notebooks.

Only aggregate results are exported. Model parameters and transaction records stay
in the local working database. Run the notebooks from a checkout of this repository.
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import tempfile
import zipfile
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

NAME = "swift_umdac_datathon_2026_fictitious_payment_data"
JULY_SECONDS = 1688169600
JULY_DAY = JULY_SECONDS // 86400
SEEDS = (2026, 7, 42)  # specified diagnostics, never selected by July performance


def source_csv() -> Path:
    """Find an explicit CSV/ZIP or extract a ZIP into its fingerprinted cache.

    A bare historical temporary CSV is deliberately not used. ZIP extraction checks
    the member size and CRC, including when reusing an existing extracted member.
    """
    explicit = os.environ.get("DATATHON_DATA")
    if explicit:
        paths = [Path(explicit).expanduser()]
        if not paths[0].is_file():
            raise FileNotFoundError(f"DATATHON_DATA does not name a file: {paths[0]}")
    else:
        places = [p / sub for p in (Path.cwd(), *Path.cwd().parents) for sub in ("", "data/raw")]
        paths = [p / f"{NAME}.{suffix}" for suffix in ("csv", "zip") for p in places]
    for path in paths:
        if not path.is_file():
            continue
        if path.suffix.lower() == ".csv":
            return path.resolve()
        if path.suffix.lower() != ".zip":
            continue
        with zipfile.ZipFile(path) as archive:
            members = [m for m in archive.infolist() if Path(m.filename).name == f"{NAME}.csv"]
            if len(members) != 1:
                raise ValueError("The ZIP must contain exactly one CSV with the organiser's dataset name")
            member = members[0]
            cache = Path(os.environ.get("DATATHON_WORK_DIR", tempfile.gettempdir())) / "datathon_sources"
            cache = cache / f"{member.CRC:08x}-{member.file_size}"
            cache.mkdir(parents=True, exist_ok=True)
            target = cache / f"{NAME}.csv"
            if target.exists():
                if fingerprint(target)["crc32"] == f"{member.CRC:08x}" and target.stat().st_size == member.file_size:
                    return target
                raise ValueError("Cached CSV does not match the ZIP member; remove that cache and retry")
            if shutil.disk_usage(cache).free < member.file_size * 1.05:
                raise OSError("Insufficient free space for the dataset CSV")
            part = target.with_suffix(".part")
            try:
                with archive.open(member) as src, part.open("wb") as dst:
                    shutil.copyfileobj(src, dst, 16 << 20)
                info = fingerprint(part)
                if info["bytes"] != member.file_size or info["crc32"] != f"{member.CRC:08x}":
                    raise ValueError("Extracted CSV failed its ZIP size/CRC check")
                part.replace(target)
            finally:
                part.unlink(missing_ok=True)
            return target
    raise FileNotFoundError("Set DATATHON_DATA to the organiser's CSV or ZIP, or place it in data/raw/")


def fingerprint(path: Path) -> dict:
    before = path.stat()
    digest, crc = hashlib.sha256(), 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(16 << 20), b""):
            digest.update(block)
            crc = zlib.crc32(block, crc)
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise RuntimeError("The source changed while it was being fingerprinted")
    return {"filename": path.name, "bytes": after.st_size,
            "sha256": digest.hexdigest(), "crc32": f"{crc:08x}"}


def connect_source(duckdb, repo: Path, notebook_name: str):
    """Use a unique scratch database and a safe filename without glob characters."""
    data = source_csv()
    source = fingerprint(data)
    explicit = Path(os.environ["DATATHON_DATA"]).expanduser() if os.environ.get("DATATHON_DATA") else None
    archive_path = explicit if explicit and explicit.suffix.lower() == ".zip" else data.with_suffix(".zip")
    if archive_path.is_file():
        with zipfile.ZipFile(archive_path) as archive:
            member = next(m for m in archive.infolist() if Path(m.filename).name == f"{NAME}.csv")
            if (source["bytes"], source["crc32"]) != (member.file_size, f"{member.CRC:08x}"):
                raise ValueError("The CSV does not match the adjacent/source ZIP member")
        source["archive_sha256"] = fingerprint(archive_path)["sha256"]
    base = Path(os.environ.get("DATATHON_WORK_DIR", tempfile.gettempdir()))
    base.mkdir(parents=True, exist_ok=True)
    scratch = tempfile.TemporaryDirectory(prefix="datathon-validation-", dir=base)
    work = Path(scratch.name)
    link = work / "source.csv"
    link.symlink_to(data)
    sql_path = str(link).replace("'", "''")
    csv = (f"read_csv('{sql_path}', types={{'EPOCH_SECONDS':'BIGINT', 'TOTAL_DURATION':'DOUBLE', "
           "'PARTICIPANT_COUNT':'DOUBLE', 'CURRENCY_CONVERSION_COUNT':'DOUBLE'})")
    con = duckdb.connect(str(work / "working.duckdb"))
    con.execute("SET memory_limit='2GB'")
    con.execute("SET threads=4")
    con.execute(f"SET temp_directory='{str(work / 'spill').replace(chr(39), chr(39) * 2)}'")
    versions = {p: importlib.metadata.version(p) for p in ("numpy", "pandas", "matplotlib", "duckdb", "ipython")}
    try:
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        revision = None
    cells = json.loads((repo / notebook_name).read_text())["cells"]
    source_cells = [{"cell_type": c["cell_type"], "source": c["source"]} for c in cells]
    manifest = {"notebook": notebook_name, "source": source, "python": platform.python_version(),
                "packages": versions, "parent_revision": revision,
                "notebook_source_sha256": hashlib.sha256(json.dumps(source_cells, sort_keys=True).encode()).hexdigest(),
                "notebook_hash_scope": "Ordered cell types and sources; execution outputs excluded",
                "helper_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "train_end_exclusive_utc": "2023-07-01", "evaluation": "July 2023, previously explored",
                "seeds": list(SEEDS)}
    return con, csv, scratch, manifest


def exact_cdf_distance(real, generated) -> float:
    """Maximum two-sample empirical CDF gap at all jumps, with ties handled exactly.

    This reports a descriptive distance, not an independence-based KS p-value.
    """
    x, y = np.asarray(real, dtype=float), np.asarray(generated, dtype=float)
    if not len(x) or not len(y) or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("CDF comparison needs two nonempty, finite samples")
    x, y = np.sort(x), np.sort(y)
    jumps = np.union1d(x, y)
    return float(np.max(np.abs(np.searchsorted(x, jumps, side="right") / len(x)
                               - np.searchsorted(y, jumps, side="right") / len(y))))


def explained(real, predicted) -> float:
    x, y = np.asarray(real, float), np.asarray(predicted, float)
    denom = np.sum((x - x.mean()) ** 2)
    return float(1 - np.sum((x - y) ** 2) / denom) if denom else float("nan")


def fit_amounts(con) -> dict:
    """Fit all level/scatter/rounding parameters on unlabelled pre-July records."""
    cells = con.execute("""SELECT sc, sb, rb, count(*) AS n, median(la) AS m FROM pay
                           WHERE NOT july AND label='' GROUP BY ALL HAVING count(*) >= 300""").df()
    countries = sorted(cells.sc.unique())
    positions = {c: i for i, c in enumerate(countries)}
    x = np.zeros((len(cells), 2 + len(countries)))
    x[:, 0], x[:, 1] = cells.sb, cells.rb
    x[np.arange(len(cells)), 2 + cells.sc.map(positions).to_numpy()] = 1
    weight = np.sqrt(cells.n.to_numpy())
    beta = np.linalg.lstsq(x * weight[:, None], cells.m.to_numpy() * weight, rcond=None)[0]
    fs, fr = map(float, beta[:2])
    level = pd.DataFrame({"sc": countries, "lv": beta[2:]})
    con.register("amount_level_frame", level)
    con.execute("CREATE OR REPLACE TABLE level_pre AS SELECT * FROM amount_level_frame")
    con.execute(f"""CREATE OR REPLACE TABLE amt_e AS SELECT p.pid, p.july, p.label, p.ob, p.sb, p.rb, p.la,
                   l.lv + {fs}*p.sb::INT + {fr}*p.rb::INT AS expected,
                   p.la - (l.lv + {fs}*p.sb::INT + {fr}*p.rb::INT) AS e
                   FROM pay p JOIN level_pre l USING(sc)""")
    con.execute("""CREATE OR REPLACE TABLE lv_bank AS SELECT ob, avg(e) AS mu FROM amt_e
                   WHERE label='' AND NOT july GROUP BY ob HAVING count(*) >= 100""")
    spread = con.execute("""SELECT stddev(e-coalesce(b.mu,0)) FROM amt_e a LEFT JOIN lv_bank b USING(ob)
                            WHERE a.label='' AND NOT a.july""").fetchone()[0]
    con.execute("""CREATE OR REPLACE TABLE amount_type_baseline AS SELECT sb, rb, avg(la) AS g
                   FROM pay WHERE NOT july AND label='' GROUP BY ALL""")
    scored = con.execute("""SELECT a.la, t.g, a.expected, a.expected+coalesce(b.mu,0) AS bank_expected,
                                   b.mu IS NOT NULL AS bank_known
                            FROM amt_e a JOIN amount_type_baseline t USING(sb,rb)
                            LEFT JOIN lv_bank b USING(ob) WHERE a.july AND a.label=''""").df()
    scores = {"types": explained(scored.la, scored.g), "country": explained(scored.la, scored.expected),
              "bank": explained(scored.la, scored.bank_expected), "n": len(scored),
              "bank_coverage": float(scored.bank_known.mean())}
    usd = con.execute("SELECT amt FROM pay WHERE NOT july AND label='' AND cur='USD'").df().amt.to_numpy()
    cents = np.rint(100 * usd).astype(np.int64)
    digits = np.char.rstrip(cents.astype(str), "0")
    nice = {"1": 1., "2": 2., "25": 2.5, "3": 3., "4": 4., "5": 5.,
            "6": 6., "7": 7., "75": 7.5, "8": 8., "9": 9.}
    shares = {k: float(np.mean(digits == k)) for k in nice}
    p15 = shares["1"] + shares["5"]
    rest = [k for k in nice if k not in ("1", "5")]
    prest = sum(shares[k] for k in rest)
    pwhole = float(np.mean(cents % 100 == 0)) - p15 - prest
    assert 0 <= p15 + prest + pwhole <= 1 and pwhole >= 0
    return {"sender_factor_log10": fs, "receiver_factor_log10": fr, "countries": len(countries),
            "spread_log10": float(spread), "point_scores": scores,
            "p15": p15, "prest": prest, "pwhole": pwhole,
            "other_digits": np.array([nice[k] for k in rest]),
            "other_weights": np.array([shares[k] for k in rest]) / prest}


def infer_rates(con, calibration_half: bool = False) -> pd.DataFrame:
    """R007 mantissas, conditional on contemporaneous amounts.

    The robustness version estimates rates on account-half 0 and scores half 1.
    Neither mode establishes absolute unit scales or forecasts future daily rates.
    """
    half = "AND sacct % 2 = 0" if calibration_half else ""
    con.execute(f"CREATE OR REPLACE TEMP VIEW rate_input AS SELECT * FROM pay WHERE label='' {half}")
    lead = con.execute("""WITH m AS (SELECT cur,dy,round(amt/pow(10,floor(la)),4) AS digits,count(*) AS n
                                    FROM rate_input WHERE amt>=1000 AND cur<>'USD' GROUP BY ALL),
                             ranked AS (SELECT *,row_number() OVER(PARTITION BY cur,dy ORDER BY n DESC,digits) AS pos FROM m)
                          SELECT cur,dy,digits,n FROM ranked WHERE pos=1""").df()
    usual = lead.loc[lead.n >= 5].groupby("cur").digits.median()

    def near(value, typical):
        if not np.isfinite(typical):
            return np.nan
        for factor in (1, 5, .5, 2, .2, 2.5, .4):
            rate = value / factor
            rate /= 10 ** np.floor(np.log10(rate))
            ratio = max(rate, typical) / min(rate, typical)
            if ratio < 1.12 or ratio > 8.9:
                return rate
        return np.nan

    lead = lead.assign(rate=[near(v, m) for v, m in zip(lead.digits, lead.cur.map(usual))])
    con.register("rate_guess", lead.dropna(subset=["rate"])[["cur", "dy", "rate"]])
    rates = con.execute("""WITH x AS (SELECT p.cur,p.dy,p.amt,p.amt/g.rate AS v FROM rate_input p
                                      JOIN rate_guess g USING(cur,dy) WHERE p.amt>=5000),
                               y AS (SELECT *,round(v/pow(10,floor(log10(v))))*pow(10,floor(log10(v))) AS k FROM x),
                               z AS (SELECT cur,dy,amt/k AS r FROM y WHERE abs(v/k-1)<3e-4)
                            SELECT cur,dy,median(r/pow(10,floor(log10(r)))) AS rate,count(*) AS support
                            FROM z GROUP BY ALL""").df()
    return rates


def generate_amounts(frame: pd.DataFrame, model: dict, seed: int):
    rng = np.random.default_rng(seed)
    latent = 10 ** (frame.expected.to_numpy() + model["spread_log10"] * rng.standard_normal(len(frame)))
    base = np.maximum(np.round(latent, 2), .01)
    rate = frame.rate.to_numpy()
    local = latent / rate
    power = 10 ** np.floor(np.log10(local))
    front, u = local / power, rng.random(len(frame))
    c_lo, c_hi = model.get("cut_15", (3.0, 7.5))
    nice15 = np.where(front < c_lo, 1., np.where(front < c_hi, 5., 10.)) * power
    other = rng.choice(model["other_digits"], len(frame), p=model["other_weights"]) * power
    cut = model["p15"] + model["prest"]
    written = np.where(u < model["p15"], nice15, np.where(u < cut, other, local))
    # Absolute FX unit scales remain unresolved for many currencies: whole-unit
    # rounding is applied at fitted rates on USD, and gentle 2-sig-digit + whole rounding on non-USD.
    is_usd = frame.cur.to_numpy() == "USD"
    whole = is_usd & (u >= cut) & (u < cut + model["pwhole"])
    written = np.where(whole, np.rint(written), written)
    p_sig2_nu = float(model.get("p_sig2_nonusd", 0.0))
    p_whole_nu = float(model.get("p_whole_nonusd", 0.0))
    if p_sig2_nu > 0.0:
        sig2_m = (~is_usd) & (u >= cut) & (u < cut + p_sig2_nu) & (written >= 10.0)
        if np.any(sig2_m):
            p10 = np.maximum(power / 10.0, 1.0)
            written = np.where(sig2_m, np.maximum(p10, np.rint(written / p10) * p10), written)
    if p_whole_nu > 0.0:
        wh_nu = (~is_usd) & (u >= cut + p_sig2_nu) & (u < cut + p_sig2_nu + p_whole_nu) & (written >= 1.0)
        if np.any(wh_nu):
            written = np.where(wh_nu, np.rint(written), written)
    r_usd_10 = model.get("usd_round_10_by_mag")
    r_usd_100 = model.get("usd_round_100_by_mag")
    if (r_usd_10 is not None or r_usd_100 is not None) and np.any(whole):
        # Partition within the existing `whole` USD interval [cut, cut + pwhole) so no RNG draws shift.
        idx_w = np.flatnonzero(whole)
        w_val = np.maximum(written[idx_w], 1.0)
        mag = np.clip(np.floor(np.log10(w_val)).astype(np.int64), 0, 9)
        u_sub = (u[idx_w] - cut) / max(float(model["pwhole"]), 1e-12)
        p100 = np.asarray(r_usd_100, dtype=np.float64)[mag] if r_usd_100 is not None else np.zeros(len(idx_w))
        p10 = np.asarray(r_usd_10, dtype=np.float64)[mag] if r_usd_10 is not None else np.zeros(len(idx_w))
        do100 = (mag >= 2) & (u_sub < p100) & (w_val % 100.0 != 0.0)
        do10 = (mag >= 1) & (~do100) & (u_sub < p100 + p10) & (w_val % 10.0 != 0.0)
        if np.any(do100):
            w_val = np.where(do100, np.maximum(100.0, np.rint(w_val / 100.0) * 100.0), w_val)
        if np.any(do10):
            w_val = np.where(do10, np.maximum(10.0, np.rint(w_val / 10.0) * 10.0), w_val)
        written = written.copy()
        written[idx_w] = w_val
    integrated = np.maximum(np.round(written * rate, 2), .01)
    return base, integrated


def one_digit_share(amount, rate) -> tuple[int, float]:
    a, r = np.asarray(amount), np.asarray(rate)
    mask = a >= 100
    v = a[mask] / r[mask]
    if not len(v):
        return 0, float("nan")
    power = 10 ** np.floor(np.log10(v))
    nearest = np.round(v / power) * power
    return len(v), float(np.mean(np.abs(v / nearest - 1) < 2e-4))


def evaluate_amounts(con, model: dict) -> dict:
    all_rates = infer_rates(con)
    split_rates = infer_rates(con, calibration_half=True)
    con.register("daily_rates_all", all_rates)
    con.register("daily_rates_half", split_rates)
    frame = con.execute("""SELECT p.pid,p.amt,p.cur,p.sc,p.sb,p.rb,p.dy,CAST(p.sacct%2 AS INTEGER) AS half,
                                   a.expected+coalesce(b.mu,0) AS expected,
                                   coalesce(r.rate,CASE WHEN p.cur='USD' THEN 1 END) AS rate,
                                   coalesce(h.rate,CASE WHEN p.cur='USD' THEN 1 END) AS split_rate
                            FROM pay p LEFT JOIN amt_e a USING(pid) LEFT JOIN lv_bank b ON p.ob=b.ob
                            LEFT JOIN daily_rates_all r ON p.cur=r.cur AND p.dy=r.dy
                            LEFT JOIN daily_rates_half h ON p.cur=h.cur AND p.dy=h.dy
                            WHERE p.july AND p.label='' ORDER BY p.pid""").df()
    frame = frame.astype({"cur": "category", "sc": "category"})
    population = len(frame)
    held_population = int((frame.half == 1).sum())
    missing = pd.DataFrame([
        {"reason": "Unlabelled July population", "payments": population},
        {"reason": "No fitted sender-country level", "payments": int(frame.expected.isna().sum())},
        {"reason": "No rate mantissa (among known country levels)", "payments": int((frame.expected.notna() & frame.rate.isna()).sum())},
        {"reason": "Full conditional cohort", "payments": int((frame.expected.notna() & frame.rate.notna()).sum())},
    ])
    full = frame.dropna(subset=["expected", "rate"]).copy()
    held = frame.loc[(frame.half == 1) & frame.expected.notna() & frame.rate.notna() & frame.split_rate.notna()].copy()
    metrics, groups, tails, shape, spikes = [], [], [], [], []
    main_real = main_base = main_integrated = None
    for scope, original, rate_column in (
        ("Full conditional reconstruction", full, "rate"),
        ("Held-out rate cohort: all-account rates", held, "rate"),
        ("Held-out rate cohort: account-half-0 rates", held, "split_rate"),
    ):
        current = original.assign(rate=original[rate_column])
        for seed in SEEDS:
            base, integrated = generate_amounts(current, model, seed)
            for variant, generated in (("Level + bank + scatter", base), ("Plus FX scale and rounding", integrated)):
                evaluation_population = population if scope == "Full conditional reconstruction" else held_population
                metrics.append({"scope": scope, "model": variant, "seed": seed, "n": len(current),
                                "population": evaluation_population, "coverage": len(current) / evaluation_population,
                                "exact_cdf_gap": exact_cdf_distance(current.amt, generated)})
            if seed != SEEDS[0]:
                continue
            if scope == "Full conditional reconstruction":
                main_real, main_base, main_integrated = current.amt.to_numpy(), base, integrated
                with_generated = current.assign(generated=integrated, week=((current.dy + 3) // 7).astype(int))
                groupings = [("Customer types", ["sb", "rb"], 1), ("Country and types", ["sc", "sb", "rb"], 300),
                             ("Currency", ["cur"], 5000), ("Week", ["week"], 1000)]
                for family, keys, minimum in groupings:
                    for key, group in with_generated.groupby(keys, observed=True, sort=True):
                        if len(group) < minimum:
                            continue
                        real_median, made_median = float(group.amt.median()), float(group.generated.median())
                        parts = key if isinstance(key, tuple) else (key,)
                        if family in ("Customer types", "Country and types"):
                            sender, receiver = ("business" if bool(v) else "individual" for v in parts[-2:])
                            label = f"Sender {sender}; receiver {receiver}"
                            if family == "Country and types":
                                label = f"{parts[0]} | {label}"
                        elif family == "Week":
                            start = pd.to_datetime((int(parts[0]) * 7 - 3) * 86400, unit="s", utc=True)
                            label = f"Week starting {start.date()} (UTC)"
                        else:
                            label = str(parts[0])
                        groups.append({"family": family, "group": label, "n": len(group),
                                       "exact_cdf_gap": exact_cdf_distance(group.amt, group.generated),
                                       "real_median_usd": real_median, "generated_median_usd": made_median,
                                       "median_relative_error": made_median / real_median - 1})
                for quantile in (.001, .01, .1, .5, .9, .99, .999):
                    observed, made = np.quantile(main_real, quantile), np.quantile(integrated, quantile)
                    tails.append({"check": f"Quantile {quantile:g}", "real": float(observed), "generated": float(made),
                                  "real_n": len(current), "generated_n": len(current)})
                for label, selector in (("Exactly USD 0.01", lambda a: a == .01),
                                        ("Below USD 1", lambda a: a < 1),
                                        ("At least USD 1 million", lambda a: a >= 1e6)):
                    tails.append({"check": label, "real": int(selector(main_real).sum()),
                                  "generated": int(selector(integrated).sum()), "real_n": len(current), "generated_n": len(current)})
                usd = current.cur.to_numpy() == "USD"
                for label, real_a, made_a, rates in (
                    ("One significant digit, USD >= 100", main_real[usd], integrated[usd], current.rate.to_numpy()[usd]),
                    ("One significant digit, non-USD >= 100", main_real[~usd], integrated[~usd], current.rate.to_numpy()[~usd]),
                ):
                    nr, sr = one_digit_share(real_a, rates)
                    ng, sg = one_digit_share(made_a, rates)
                    shape.append({"check": label, "real": sr, "generated": sg, "real_n": nr, "generated_n": ng})
                shape.append({"check": "Whole USD amounts", "real": float(np.mean(np.abs(main_real[usd]-np.rint(main_real[usd]))<1e-6)),
                              "generated": float(np.mean(np.abs(integrated[usd]-np.rint(integrated[usd]))<1e-6)),
                              "real_n": int(usd.sum()), "generated_n": int(usd.sum())})
                for currency, values in (("USD", (1, 10, 100, 500, 1000, 5000, 10000, 50000)), ("EUR", (1000, 5000, 10000))):
                    selected = current.cur.to_numpy() == currency
                    real_local = main_real[selected] / current.rate.to_numpy()[selected]
                    made_local = integrated[selected] / current.rate.to_numpy()[selected]
                    for value in values:
                        spikes.append({"currency": currency, "local_amount_using_rate_mantissa": value,
                                       "real": int(np.sum(np.abs(real_local/value-1)<2e-4)),
                                       "generated": int(np.sum(np.abs(made_local/value-1)<2e-4)), "n": int(selected.sum())})
    missing.loc[len(missing)] = {"reason": "All account-half-1 July payments", "payments": held_population}
    missing.loc[len(missing)] = {"reason": "Paired rate robustness cohort", "payments": len(held)}
    return {"model": model, "metrics": pd.DataFrame(metrics), "groups": pd.DataFrame(groups),
            "tails": pd.DataFrame(tails), "shape": pd.DataFrame(shape), "spikes": pd.DataFrame(spikes),
            "coverage": missing, "real": main_real, "base": main_base, "integrated": main_integrated,
            "rate_pairs": {"all_accounts": len(all_rates), "calibration_half": len(split_rates)},
            "held_out_rate_population": held_population}


def json_value(value):
    if isinstance(value, dict):
        return {str(k): json_value(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [json_value(v) for v in value]
    if isinstance(value, (np.integer, np.bool_)):
        return value.item()
    if isinstance(value, (np.floating, float)):
        return float(value) if np.isfinite(value) else None
    return value


def export_amount_results(result: dict, directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    tables = {}
    for key in ("metrics", "groups", "tails", "shape", "spikes", "coverage"):
        table = result[key]
        table.to_csv(directory / f"amount_{key}.csv", index=False)
        tables[key] = table.to_dict("records")
    tables["rate_pairs"] = result["rate_pairs"]
    tables["held_out_rate_population"] = result["held_out_rate_population"]
    tables["conditions"] = ["Observed July currency/day and customer/bank attributes",
                            "Rate mantissas estimated from contemporaneous amounts",
                            "Whole-unit rounding applied only to USD; absolute non-USD units remain unresolved",
                            "July already explored: robustness checks, not a new blind holdout",
                            "The full and account-split rate models share an identical paired comparison cohort"]
    (directory / "amount_validation.json").write_text(json.dumps(json_value(tables), indent=2, allow_nan=False) + "\n")


def ledger_row(group, metric, value, population, eligible, *, numerator=None, baseline=None,
               validation, conditions, unit="fraction", confidence="High within stated scope", **extra):
    if not 0 <= eligible <= population:
        raise ValueError("Eligible count must be within its population")
    if numerator is not None and not 0 <= numerator <= eligible:
        raise ValueError("Numerator must be within eligible count")
    return dict(group=group, metric=metric, value=value, unit=unit, population=int(population),
                eligible=int(eligible), excluded=int(population-eligible), coverage=eligible/population if population else None,
                numerator=None if numerator is None else int(numerator), denominator=int(eligible), baseline=baseline,
                validation=validation, conditions=conditions, confidence=confidence, **extra)


def export_ledger(rows, manifest, directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    data = json_value(rows)
    pd.DataFrame(data).to_csv(directory / "results_ledger.csv", index=False)
    (directory / "results_ledger.json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    (directory / "run_manifest.json").write_text(json.dumps(json_value(manifest), indent=2, allow_nan=False) + "\n")


def final_round_result(name: str) -> dict:
    """Aggregate result of a final-round test, saved by scripts/final_round_20261128 (no payment rows)."""
    return json.loads((Path(__file__).resolve().parent / "outputs" / "final_round_20261128" / f"{name}.json").read_text())
