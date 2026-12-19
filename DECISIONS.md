# DECISIONS — Həftə 4 (ID: 2026201137 — Həsənova Şəhla, M2026201137)

## Qərar 1. Retry sayı və gecikmə
- **Seçim:** timeout 5 san; maksimum 8 cəhd; gecikmə = `U(0, min(20, 1·2^(n-1)))` (full jitter); `429` olduqda `Retry-After` + `U(0, 0.5)` san.
- **Retry olunur:** 429, 5xx, timeout/şəbəkə xətası, sınıq JSON. **Olunmur:** 404 və digər 4xx (təkrar nəticəni dəyişməz).
- **Əsaslandırma:** API-nin xəta ehtimalı 15–24%-dir. Bir cəhdin uğursuzluq ehtimalı p ≈ 0.24 olsa, 8 ardıcıl uğursuzluq ≈ 0.24⁸ ≈ 1·10⁻⁵ — bir günün ~5–8 səhifəsi üçün praktik olaraq 0.
- **Rədd edilən alternativ:** sabit `sleep(2)`. Səbəb: bütün klientlər eyni anda təkrar edir (thundering herd), jitter bunu dağıdır; həm də lazımsız yerə gözləyir.

## Qərar 2. İdempotentlik üsulu
- **Seçim:** gold cədvəlində `PRIMARY KEY (sensor, day)` + `INSERT … ON CONFLICT (sensor, day) DO UPDATE` (DuckDB), bir tranzaksiyada.
- **Əsaslandırma:** eyni günü neçə dəfə işə salsaq da sətir sayı dəyişmir; yenidən hesablanmış dəyərlər köhnələrin üstünə yazılır (düzəliş də olur). Bronze/silver/gold fayl yolları gündən asılıdır və təkrar yazılır (atomik `tmp → replace`).
- **Rədd edilən alternativ:** `DELETE WHERE day=? + INSERT`. Səbəb: iki əməliyyat arasında xəta olarsa gün boş qala bilər; upsert tək atomik addımdır. Həmçinin `INSERT OR IGNORE` — səbəb: düzəldilmiş datanı yeniləmir.

## Qərar 3. Partisiyalama və saxlama
- **Seçim:** gün üzrə partisiya: `bronze/<tarix>/page_<n>.json`, `silver/day=<tarix>/readings.parquet`, `gold/day=<tarix>/gold.parquet`. Airflow run-ı `ds` ilə məhz bir günü emal edir.
- **Əsaslandırma:** backfill və yenidən işə salma yalnız lazım olan günə toxunur; Parquet tiplərı saxlayır (ts → datetime, temp/pm25 → float).
- **Rədd edilən alternativ:** hamısını tək böyük fayla əlavə etmək (append). Səbəb: təkrar run dublikat yaradır, bir günü düzəltmək üçün bütün faylı yenidən yazmaq lazım olur.

## Qərar 4. Verilənlər bazası və Airflow paralelliyi
- **Seçim:** DuckDB (`ON CONFLICT` dəstəkləyir, Parquet-i birbaşa oxuyur/yazır) və DAG-da `max_active_runs=1`.
- **Əsaslandırma:** DuckDB eyni anda tək yazıcıya icazə verir; run-ları ardıcıl icra etmək `database is locked` xətasının qarşısını alır. Windows-da Smart App Control imzasız Python native modullarını (pandas/pyarrow) blokladığı üçün imzalı `duckdb.exe` CLI seçildi.
- **Rədd edilən alternativ:** PostgreSQL — daha çox paralellik verir, lakin bu tapşırıq üçün əlavə server və quraşdırma yükü artıqdır.
