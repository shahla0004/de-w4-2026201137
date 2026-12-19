"""logs/pipeline.log-dan rəqəmləri çıxarıb REPORT.md yaradır:  python -m src.report"""
import re
from collections import Counter
from . import config
from .duck import query_rows

LOG = config.LOG_FILE


def main():
    http = Counter()
    retries = 0
    waits = []
    longest = (0.0, "")
    for line in LOG.read_text(encoding="utf-8").splitlines():
        m = re.search(r"HTTP date=(\S+) page=(\d+) attempt=(\d+) status=(\S+)", line)
        if m:
            http[m.group(4)] += 1
        m = re.search(r"RETRY date=(\S+) page=(\d+) attempt=(\d+) reason=(\S+) wait=([\d.]+)", line)
        if m:
            retries += 1
            w = float(m.group(5)); waits.append(w)
            if w > longest[0]:
                longest = (w, f"date={m.group(1)} page={m.group(2)} attempt={m.group(3)} reason={m.group(4)}")

    db = config.DB_PATH
    total = sum(http.values())
    rows = int(query_rows("SELECT COUNT(*) FROM gold_daily;", db=db)[0][0])
    by_hours = query_rows(
        "SELECT sensor, day, hours_pm25_gt35, max_pm25 FROM gold_daily "
        "ORDER BY hours_pm25_gt35 DESC, max_pm25 DESC LIMIT 3;", db=db)
    by_max = query_rows(
        "SELECT sensor, day, max_pm25, hours_pm25_gt35 FROM gold_daily "
        "ORDER BY max_pm25 DESC LIMIT 3;", db=db)
    city = query_rows("SELECT DISTINCT city FROM gold_daily ORDER BY city;", db=db)

    md = f"""# REPORT — Həftə 4 (ID: {config.STUDENT_ID})

Tələbə: {config.STUDENT_NAME} (M{config.STUDENT_ID})

Mənbə: `logs/pipeline.log` (bütün işə salmalar: günlük testlər, idempotentlik sübutu, Airflow backfill).
Şəhər: {', '.join(c[0] for c in city)}.

## 1. Sorğu statistikası (logdan)

| Göstərici | Say |
|---|---|
| Cəmi HTTP sorğusu | {total} |
| Uğurlu (200) | {http.get('200', 0)} |
| 429 (Too Many Requests) | {http.get('429', 0)} |
| 503 (Service Unavailable) | {http.get('503', 0)} |
| Digər (timeout / şəbəkə xətası) | {http.get('ERR', 0)} |
| Təkrar cəhd (RETRY) | {retries} |
| Ən uzun gözləmə | {longest[0]:.2f} san ({longest[1] or '—'}) |

Yoxlama: {total} = {http.get('200',0)} + {http.get('429',0)} + {http.get('503',0)} + {http.get('ERR',0)} → {'doğrudur' if total == http.get('200',0)+http.get('429',0)+http.get('503',0)+http.get('ERR',0) else 'digər status kodları da var'}.

## 2. Gold cədvəli

Cədvəldə cəmi {rows} sətir (sensor × gün).

PM2.5 > 35 olan saatların sayı ən çox olan (sensor, gün):

| Sensor | Gün | Saat (>35) | Max PM2.5 |
|---|---|---|---|
""" + "\n".join(f"| {s} | {d} | {h} | {m} |" for s, d, h, m in by_hours) + """

Ən yüksək PM2.5 maksimumu olan (sensor, gün):

| Sensor | Gün | Max PM2.5 | Saat (>35) |
|---|---|---|---|
""" + "\n".join(f"| {s} | {d} | {m} | {h} |" for s, d, m, h in by_max) + """

**Cavab:** "həddi ən çox aşan" = PM2.5 > 35 olan saatların sayı ən çox olan cüt → birinci cədvəlin ilk sətri.

## 3. Maraqlı məsləhətlərdən nə öyrəndim

- `curl -i` : cavabın status kodunu və başlıqlarını göstərir; 429 cavabındakı `Retry-After: 2` başlığı serverin nə qədər gözləmək istədiyini birbaşa bildirir və retry siyasətində nəzərə alınmalıdır.
- `mock_api_w4.py` kodunu oxumaq: `FAIL = 0.15 + (SID % 10) / 100` olduğunu (ID 2026201137 üçün 22%), hər günün 4 sensor × 24 saat = 96 sətir və `per_page=20` ilə 5 səhifə olduğunu kodla təsdiqlədim.
"""
    (config.ROOT / "REPORT.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
