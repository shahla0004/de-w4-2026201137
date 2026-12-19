# Həftə 4 — Etibarsız API-dən idempotent pipeline (ID: 2026201137)

Tələbə: **Həsənova Şəhla** (M2026201137)

## Quraşdırma
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install requests tenacity
# Parquet və DuckDB üçün DuckDB CLI (duckdb.exe) lazımdır:
#   https://github.com/duckdb/duckdb/releases (duckdb_cli-windows-amd64.zip -> duckdb.exe)
#   və ya DUCKDB_EXE env dəyişəni ilə yolunu göstərin
```
Qeyd: bu maşında `pandas`/`pyarrow` əvəzinə DuckDB CLI istifadə olunur, çünki Windows Smart App Control imzasız native Python modullarını bloklayır; `duckdb.exe` imzalıdır və Parquet + `ON CONFLICT` upsert-i tam dəstəkləyir. `warehouse.duckdb` SQLite deyil, DuckDB faylıdır.

## İş ardıcıllığı
```bash
# Terminal 1 — fərdi API
python mock_api_w4.py 2026201137

# Terminal 2
curl -i "http://localhost:8000/v1/readings?date=2026-11-03&page=1&per_page=20"   # 1-ci tapşırıq
python -m src.pipeline --date 2026-11-03                                         # extract→transform→load
python -m src.pipeline --date 2026-11-03 --prove                                 # idempotentlik: COUNT(*) 2 dəfə
python -m src.report                                                             # REPORT.md (logdan)
```
Müdafiədə: `python -m src.pipeline --date 2026-11-03 --max-attempts 3 --base-delay 0.5 --timeout 2`

## Airflow (Linux/macOS/WSL)
```bash
pip install apache-airflow
export AIRFLOW_HOME=$PWD/airflow_home
export AIRFLOW__CORE__DAGS_FOLDER=$PWD/dags
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export STUDENT_ID=2026201137
airflow dags test week4_2026201137 2026-11-03                    # tək run, UI-sız
airflow standalone                                          # UI: http://localhost:8080
airflow dags backfill week4_2026201137 -s 2026-11-01 -e 2026-11-07   # (Airflow 3: UI-da Trigger/Backfill)
```
`catchup=True` olduğu üçün DAG-ı aktivləşdirəndə 7 run avtomatik yaranır.

## Təhvil siyahısı
- [ ] `python set_id.py 2026201137` edilib, `dags/week4_2026201137.py` var
- [ ] ≥6 mənalı commit: `extract`, `retry`, `transform`, `load`, `idempotentlik`, `DAG`
- [ ] `logs/pipeline.log` repoya əlavə olunub (`data/`-nı yükləməyin)
- [ ] `REPORT.md` (python -m src.report) + "maraqlı məsləhətlər" bölməsi (≥2, hər biri 1 cümlə)
- [ ] `DECISIONS.md`, `AI_USAGE.md`
- [ ] `screenshots/`: terminalda `whoami`, `date` və ID; idempotentlik (COUNT(*) 2 dəfə eyni); Airflow qraf görünüşü, 7 uğurlu run, bir taskın logu (DAG adı `week4_2026201137`)
- [ ] GitHub: `de-w4-2026201137`, növbəti dərsdən 1 gün əvvəl

## Təklif olunan commit ardıcıllığı
```bash
git init && git add src/config.py src/log.py src/extract.py && git commit -m "extract: səhifələmə generatoru, bronze"
# sonra retry (backoff+jitter+Retry-After), transform, load, idempotentlik, DAG, report/docs
```
