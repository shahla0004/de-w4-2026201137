"""EXTRACT: səhifələmə generatoru və bronze xam JSON."""
import json, logging
from pathlib import Path
import requests
from . import config

log = logging.getLogger("pipeline.extract")


class ExtractError(Exception):
    pass


def fetch_page(session: requests.Session, day: str, page: int) -> dict:
    params = {"date": day, "page": page, "per_page": config.PER_PAGE}
    r = session.get(config.BASE_URL, params=params, timeout=config.TIMEOUT)
    if r.status_code != 200:
        raise ExtractError(f"status {r.status_code}: date={day} page={page}")
    return r.json()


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
