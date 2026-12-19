# Müdafiə üçün qısa izah (öz sözlərinizlə təkrar edə bilməlisiniz)

**Axın:** `extract` (API → bronze JSON) → `transform` (silver Parquet → gold aqreqat, DuckDB CLI ilə) → `load` (DuckDB `ON CONFLICT` upsert).

**Retry (src/extract.py, `fetch_page`):** hər cəhd loglanır. 200 → qaytar. 429/5xx/timeout → gözlə və təkrarla. Digər 4xx → dərhal xəta. 429-da `Retry-After` oxunur, əks halda `backoff_delay(attempt)`.

**Full jitter nədir:** gözləmə `U(0, min(cap, base·2^(n-1)))`. Minlərlə klient eyni "2 san gözlə" desə hamısı eyni anda qayıdır və serveri yenidən çökdürür; təsadüfi gecikmə yükü zamana yayır.

**Generator:** `iter_pages` bir səhifə `yield` edir, yaddaşda hamısını saxlamır; boş və ya `per_page`-dən qısa səhifədə dayanır.

**Idempotentlik:** `PRIMARY KEY(sensor, day)` + `ON CONFLICT DO UPDATE`. Eyni günü təkrar işlətdikdə eyni açarlar üzərinə yazılır → `COUNT(*)` dəyişmir.

**Mümkün müəllim istəkləri və cavab:**
| İstək | Necə |
|---|---|
| Retry sayını 2-yə endir | `--max-attempts 2` — bəzi səhifələr `FAIL` ilə dayanacaq (təbii) |
| Timeout-u çox kiçilt | `--timeout 0.001` → `status=ERR` və retry-lar loga düşür |
| API xəta ehtimalını artır | `mock_api_w4.py`-də `FAIL = 0.6` yazıb serveri yenidən işə salın |
| Gecikməni dəyiş | `--base-delay 0.2 --max-delay 5` |
| İdempotentliyi göstər | `--prove` |

**Gözlənilən suallar:** Niyə 404 retry olunmur? Niyə `max_active_runs=1`? `ds` nədir? Niyə upsert, `INSERT OR IGNORE` yox? Hesabat rəqəmləri haradan? (→ `logs/pipeline.log`, `src/report.py`).
