# REPORT — Həftə 4 (ID: 2026201137)

Tələbə: Həsənova Şəhla (M2026201137)

Mənbə: `logs/pipeline.log` (bütün işə salmalar: günlük testlər, idempotentlik sübutu, Airflow backfill).
Şəhər: Quba.

## 1. Sorğu statistikası (logdan)

| Göstərici | Say |
|---|---|
| Cəmi HTTP sorğusu | 71 |
| Uğurlu (200) | 50 |
| 429 (Too Many Requests) | 6 |
| 503 (Service Unavailable) | 15 |
| Digər (timeout / şəbəkə xətası) | 0 |
| Təkrar cəhd (RETRY) | 21 |
| Ən uzun gözləmə | 2.40 san (date=2026-11-01 page=1 attempt=1 reason=429) |

Yoxlama: 71 = 50 + 6 + 15 + 0 → doğrudur.

## 2. Gold cədvəli

Cədvəldə cəmi 28 sətir (sensor × gün).

PM2.5 > 35 olan saatların sayı ən çox olan (sensor, gün):

| Sensor | Gün | Saat (>35) | Max PM2.5 |
|---|---|---|---|
| S50-3 | 2026-11-03 | 9 | 56.1 |
| S50-3 | 2026-11-02 | 7 | 53.8 |
| S50-1 | 2026-11-05 | 7 | 47.9 |

Ən yüksək PM2.5 maksimumu olan (sensor, gün):

| Sensor | Gün | Max PM2.5 | Saat (>35) |
|---|---|---|---|
| S50-1 | 2026-11-01 | 62.1 | 5 |
| S50-2 | 2026-11-04 | 57.9 | 5 |
| S50-3 | 2026-11-03 | 56.1 | 9 |

**Cavab:** "həddi ən çox aşan" = PM2.5 > 35 olan saatların sayı ən çox olan cüt → birinci cədvəlin ilk sətri.

## 3. Maraqlı məsləhətlərdən nə öyrəndim

- `curl -i` : cavabın status kodunu və başlıqlarını göstərir; 429 cavabındakı `Retry-After: 2` başlığı serverin nə qədər gözləmək istədiyini birbaşa bildirir və retry siyasətində nəzərə alınmalıdır.
- `mock_api_w4.py` kodunu oxumaq: `FAIL = 0.15 + (SID % 10) / 100` olduğunu (ID 2026201137 üçün 22%), hər günün 4 sensor × 24 saat = 96 sətir və `per_page=20` ilə 5 səhifə olduğunu kodla təsdiqlədim.
