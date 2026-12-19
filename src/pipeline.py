"""CLI:  python -m src.pipeline --date 2026-11-03
        python -m src.pipeline --start 2026-11-01 --end 2026-11-07
        python -m src.pipeline --date 2026-11-03 --prove      # idempotentlik sübutu
Müdafiə üçün:  --max-attempts 3 --base-delay 0.5 --timeout 2
"""
import argparse, datetime as dt, logging
from . import config
from .log import setup_logging
from . import extract, transform, load

log = logging.getLogger("pipeline.main")


def run_day(day: str) -> int:
    extract.extract_day(day)
    transform.build_silver(day)
    transform.build_gold(day)
    return load.load_day(day)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--start"); ap.add_argument("--end")
    ap.add_argument("--prove", action="store_true", help="eyni günü 2 dəfə işə sal, COUNT(*) göstər")
    ap.add_argument("--max-attempts", type=int); ap.add_argument("--base-delay", type=float)
    ap.add_argument("--max-delay", type=float); ap.add_argument("--timeout", type=float)
    a = ap.parse_args()
    if a.max_attempts: config.MAX_ATTEMPTS = a.max_attempts
    if a.base_delay is not None: config.BASE_DELAY = a.base_delay
    if a.max_delay: config.MAX_DELAY = a.max_delay
    if a.timeout: config.TIMEOUT = a.timeout

    setup_logging()
    log.info("START id=%s max_attempts=%d base_delay=%.2f max_delay=%.1f timeout=%.1f",
             config.STUDENT_ID, config.MAX_ATTEMPTS, config.BASE_DELAY, config.MAX_DELAY, config.TIMEOUT)
    if a.start and a.end:
        d, end = dt.date.fromisoformat(a.start), dt.date.fromisoformat(a.end)
        days = []
        while d <= end:
            days.append(d.isoformat()); d += dt.timedelta(days=1)
    else:
        days = [a.date or dt.date.today().isoformat()]

    for day in days:
        if a.prove:
            print(f"\n=== {day}: 1-ci işə salma ===")
            run_day(day); c1 = load.count_rows(); print(f"COUNT(*) = {c1}")
            print(f"=== {day}: 2-ci işə salma (eyni gün) ===")
            run_day(day); c2 = load.count_rows(); print(f"COUNT(*) = {c2}")
            print("NƏTİCƏ:", "idempotentdir (dəyişmədi)" if c1 == c2 else "XƏTA: say dəyişdi!")
            log.info("PROVE date=%s first=%d second=%d idempotent=%s", day, c1, c2, c1 == c2)
        else:
            run_day(day)
    log.info("DONE days=%d table_count=%d", len(days), load.count_rows())


if __name__ == "__main__":
    main()
