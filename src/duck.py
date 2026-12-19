"""DuckDB CLI (duckdb.exe) ilə SQL icra köməkçisi.

Niyə CLI? Windows-da Smart App Control (WDAC) imzasız native Python modullarını
(numpy, pyarrow, duckdb pyd) bloklayır; rəsmi duckdb.exe isə imzalıdır və işləyir.
"""
import csv
import io
import subprocess
from . import config


def run_sql(sql: str, db=None, csv_mode: bool = False) -> str:
    cmd = [config.DUCKDB_BIN, "-no-agent"]
    if csv_mode:
        cmd += ["-csv", "-noheader"]
    if db is not None:
        cmd += [str(db)]
    cmd += ["-c", sql]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if res.returncode != 0:
        raise RuntimeError(f"DuckDB xətası: {(res.stderr or res.stdout).strip()}")
    return res.stdout.strip()


def query_rows(sql: str, db=None) -> list[tuple]:
    out = run_sql(sql, db=db, csv_mode=True)
    if not out:
        return []
    return [tuple(r) for r in csv.reader(io.StringIO(out))]


def sql_str(value) -> str:
    return "'" + str(value).replace("'", "''") + "'"
