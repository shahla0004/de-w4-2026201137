"""TRANSFORM: bronze (JSON) -> silver (Parquet, tiplər) -> gold (sensor x gün aqreqatı).

Parquet yazmaq/oxumaq üçün DuckDB CLI istifadə olunur (pandas/pyarrow tələb etmir).
"""
import json
import logging
import re
from . import config
from .duck import run_sql, sql_str

log = logging.getLogger("pipeline.transform")


def _page_no(p):
    return int(re.search(r"page_(\d+)", p.name).group(1))


def build_silver(day: str):
    files = sorted((config.BRONZE / day).glob("page_*.json"), key=_page_no)
    rows, seen = [], set()
    for f in files:
        for item in json.loads(f.read_text(encoding="utf-8"))["items"]:
            key = (item["sensor"], item["ts"])
            if key in seen:
                continue
            seen.add(key)
            rows.append(item)

    out = (config.SILVER / f"day={day}" / "readings.parquet").resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.parent / "_tmp_readings.ndjson"
    with tmp.open("w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    run_sql(f"""
        COPY (
            SELECT sensor::VARCHAR AS sensor,
                   city::VARCHAR   AS city,
                   ts::TIMESTAMP   AS ts,
                   temp_c::DOUBLE  AS temp_c,
                   pm25::DOUBLE    AS pm25
            FROM read_json_auto({sql_str(tmp.as_posix())}, format='newline_delimited')
            ORDER BY sensor, ts
        ) TO {sql_str(out.as_posix())} (FORMAT PARQUET);
    """)
    tmp.unlink(missing_ok=True)
    log.info("SILVER date=%s rows=%d file=%s", day, len(rows), out)
    return rows


def build_gold(day: str):
    silver = (config.SILVER / f"day={day}" / "readings.parquet").resolve()
    out = (config.GOLD / f"day={day}" / "gold.parquet").resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    run_sql(f"""
        COPY (
            SELECT sensor,
                   {sql_str(day)} AS day,
                   city,
                   round(avg(temp_c), 2) AS avg_temp_c,
                   max(pm25)             AS max_pm25,
                   CAST(sum(CASE WHEN pm25 > {config.PM25_LIMIT} THEN 1 ELSE 0 END) AS BIGINT) AS hours_pm25_gt35
            FROM read_parquet({sql_str(silver.as_posix())})
            GROUP BY sensor, city
            ORDER BY sensor
        ) TO {sql_str(out.as_posix())} (FORMAT PARQUET);
    """)
    n = run_sql(f"SELECT COUNT(*) FROM read_parquet({sql_str(out.as_posix())});", csv_mode=True)
    log.info("GOLD date=%s rows=%s", day, n)
    return int(n)
