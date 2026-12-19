"""LOAD: gold (Parquet) -> DuckDB cədvəli, (sensor, day) açarı ilə UPSERT (ON CONFLICT).

Təkrar işə salmaq sətir sayını dəyişmir. Bütün əməliyyat bir tranzaksiyadadır.
"""
import logging
from . import config
from .duck import run_sql, query_rows, sql_str

log = logging.getLogger("pipeline.load")

DDL = """
CREATE TABLE IF NOT EXISTS gold_daily (
    sensor TEXT NOT NULL,
    day TEXT NOT NULL,
    city TEXT,
    avg_temp_c DOUBLE,
    max_pm25 DOUBLE,
    hours_pm25_gt35 INTEGER,
    PRIMARY KEY (sensor, day)
);"""


def _db():
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return config.DB_PATH


def count_rows() -> int:
    run_sql(DDL, db=_db())
    return int(query_rows("SELECT COUNT(*) FROM gold_daily;", db=_db())[0][0])


def load_day(day: str) -> int:
    gold = (config.GOLD / f"day={day}" / "gold.parquet").resolve()
    sql = f"""
        BEGIN TRANSACTION;
        {DDL}
        INSERT INTO gold_daily (sensor, day, city, avg_temp_c, max_pm25, hours_pm25_gt35)
        SELECT sensor::VARCHAR,
               day::VARCHAR,
               city::VARCHAR,
               avg_temp_c::DOUBLE,
               max_pm25::DOUBLE,
               hours_pm25_gt35::INTEGER
        FROM read_parquet({sql_str(gold.as_posix())})
        ON CONFLICT (sensor, day) DO UPDATE SET
            city = excluded.city,
            avg_temp_c = excluded.avg_temp_c,
            max_pm25 = excluded.max_pm25,
            hours_pm25_gt35 = excluded.hours_pm25_gt35;
        COMMIT;
    """
    run_sql(sql, db=_db())
    upserted = int(query_rows(f"SELECT COUNT(*) FROM read_parquet({sql_str(gold.as_posix())});", db=_db())[0][0])
    total = count_rows()
    log.info("LOAD date=%s upserted=%d table_count=%d", day, upserted, total)
    return total
