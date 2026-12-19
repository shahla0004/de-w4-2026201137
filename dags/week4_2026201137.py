"""week4_2026201137: extract -> transform -> load. Hər run bir məntiqi günü (ds) emal edir."""
import sys, datetime as dt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # repo kökü -> "src" paketi

from airflow import DAG
try:
    from airflow.providers.standard.operators.python import PythonOperator  # Airflow 3
except ImportError:
    from airflow.operators.python import PythonOperator                      # Airflow 2

STUDENT_ID = "2026201137"


def _extract(ds, **_):
    from src.log import setup_logging
    setup_logging()
    from src import extract
    extract.extract_day(ds)


def _transform(ds, **_):
    from src.log import setup_logging
    setup_logging()
    from src import transform
    transform.build_silver(ds)
    transform.build_gold(ds)


def _load(ds, **_):
    from src.log import setup_logging
    setup_logging()
    from src import load
    load.load_day(ds)


with DAG(
    dag_id=f"week4_{STUDENT_ID}",
    start_date=dt.datetime(2026, 11, 1),
    end_date=dt.datetime(2026, 11, 7),
    schedule="@daily",
    catchup=True,            # backfill: 2026-11-01 .. 2026-11-07
    max_active_runs=1,       # DuckDB tək yazıcı: run-lar ardıcıl
    default_args={
        "retries": 3,
        "retry_delay": dt.timedelta(seconds=10),
        "retry_exponential_backoff": True,
    },
    tags=["week4", "data-engineering"],
) as dag:
    t_extract = PythonOperator(task_id="extract", python_callable=_extract, op_kwargs={"ds": "{{ ds }}"})
    t_transform = PythonOperator(task_id="transform", python_callable=_transform, op_kwargs={"ds": "{{ ds }}"})
    t_load = PythonOperator(task_id="load", python_callable=_load, op_kwargs={"ds": "{{ ds }}"})
    t_extract >> t_transform >> t_load
