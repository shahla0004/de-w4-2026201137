"""EXTRACT: retry + exponensial backoff (full jitter) + Retry-After + səhifələmə generatoru."""
import json, logging, random, time
from pathlib import Path
import requests
from . import config

log = logging.getLogger("pipeline.extract")
RETRY_STATUS = {429, 500, 502, 503, 504}


class ExtractError(Exception):
    pass


def backoff_delay(attempt: int) -> float:
    """Full jitter: U(0, min(cap, base * 2^(attempt-1))). Klientlər eyni anda təkrarlamır."""
    ceiling = min(config.MAX_DELAY, config.BASE_DELAY * 2 ** (attempt - 1))
    return random.uniform(0, ceiling)


def fetch_page(session: requests.Session, day: str, page: int) -> dict:
    params = {"date": day, "page": page, "per_page": config.PER_PAGE}
    for attempt in range(1, config.MAX_ATTEMPTS + 1):
        t0 = time.monotonic()
        try:
            r = session.get(config.BASE_URL, params=params, timeout=config.TIMEOUT)
        except (requests.Timeout, requests.ConnectionError) as e:
            log.warning("HTTP date=%s page=%d attempt=%d status=ERR elapsed=%.3f error=%s",
                        day, page, attempt, time.monotonic() - t0, type(e).__name__)
            reason, wait = "network", backoff_delay(attempt)
        else:
            status = r.status_code
            log.info("HTTP date=%s page=%d attempt=%d status=%d elapsed=%.3f",
                     day, page, attempt, status, time.monotonic() - t0)
            if status == 200:
                try:
                    return r.json()
                except ValueError:
                    reason, wait = "badjson", backoff_delay(attempt)
            elif status in RETRY_STATUS:
                reason = str(status)
                ra = r.headers.get("Retry-After")
                if ra and ra.replace(".", "", 1).isdigit():
                    # serverin istədiyinə hörmət + kiçik jitter (sürü effektinin qarşısı)
                    wait = float(ra) + random.uniform(0, 0.5)
                else:
                    wait = backoff_delay(attempt)
            else:
                # 4xx (404 və s.) — təkrarın mənası yoxdur
                raise ExtractError(f"qeyri-təkrarlanan status {status}: date={day} page={page}")
        if attempt == config.MAX_ATTEMPTS:
            break
        log.warning("RETRY date=%s page=%d attempt=%d reason=%s wait=%.2f", day, page, attempt, reason, wait)
        time.sleep(wait)
    log.error("FAIL date=%s page=%d bütün %d cəhd uğursuz oldu", day, page, config.MAX_ATTEMPTS)
    raise ExtractError(f"səhifə alınmadı: date={day} page={page}")


def iter_pages(day: str):
    """Generator: səhifələri ardıcıl oxuyur, boş/yarımçıq səhifədə dayanır."""
    with requests.Session() as s:
        page = 1
        while True:
            payload = fetch_page(s, day, page)
            items = payload.get("items", [])
            if not items:
                return
            yield page, payload
            if len(items) < config.PER_PAGE:
                return
            page += 1


def extract_day(day: str) -> list[Path]:
    """Xam cavabları bronze/<tarix>/page_<n>.json kimi saxlayır (təkrar işə salmaq təhlükəsizdir)."""
    out_dir = config.BRONZE / day
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("page_*.json"):
        old.unlink()
    paths = []
    for page, payload in iter_pages(day):
        p = out_dir / f"page_{page}.json"
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        tmp.replace(p)  # atomik yazı
        paths.append(p)
    log.info("EXTRACT date=%s pages=%d", day, len(paths))
    if not paths:
        raise ExtractError(f"{day} üçün data yoxdur")
    return paths
