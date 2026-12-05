# A3 data-check evidence

Generated 2026-12-05 18:29:23 UTC by `python -m checks.data_checks`. Definitions: `../GLOSSARY.md`.

## Eligibility funnel (2024 + 2025 Queens sales)
| Step | Rows |
|---|---|
| total_sales | 52,261 |
| after_category_filter | 31,119 |
| after_price_filter | 15,569 |
| after_pluto_match | 15,559 |
| eligible | 15,559 |

Eligible by year: {'2024': 7651, '2025': 7908}

## Labels (2025 target sales)
- Target sales: 7,908 · labeled: 7,894 · skipped (<20 comps): 14
- **Share of 1s: 0.5359**
- Dev Jan–Jun: {'labeled': 3750, 'share_of_1s': 0.5413} · Holdout Jul–Dec: {'labeled': 4144, 'share_of_1s': 0.5309}
- Lots with >1 labeled sale: 239 · ZIPs with labels: 59
- Comparison-count quantiles: {'p0': 0.0, 'p25': 120.0, 'p50': 154.0, 'p75': 219.25, 'p100': 366.0}

## PLUTO 24v2 columns
- Queens lots: 324,694 · total columns: 92
- Candidate columns present: zipcode, lotarea, bldgarea, resarea, yearbuilt, yearalter1, numfloors, numbldgs, unitsres, unitstotal, lotfront, lotdepth, bldgfront, bldgdepth, bldgclass, landuse, assesstot, assessland, builtfar, residfar, latitude, longitude, histdist, proxcode, irrlotcode, lottype, bsmtcode
- Candidate columns **missing**: none

## Outlier profile (eligible sales)
| Column | nulls | zeros | min | p01 | median | p99 | max |
|---|---|---|---|---|---|---|---|
| sale_price | 0 | 0 | 10000.0 | 142683.72 | 880000.0 | 2295980.6 | 14000000.0 |
| lotarea | 0 | 0 | 200.0 | 1250.0 | 2850.0 | 11899.08 | 12253428.0 |
| bldgarea | 0 | 37 | 0.0 | 753.16 | 1600.0 | 4960.8 | 1600000.0 |
| yearbuilt | 0 | 47 | 0.0 | 1901.0 | 1935.0 | 2020.0 | 2023.0 |
| numfloors | 55 | 0 | 1.0 | 1.0 | 2.0 | 3.0 | 4.0 |
| unitsres | 0 | 38 | 0.0 | 1.0 | 1.0 | 3.0 | 1887.0 |
| assesstot | 0 | 12 | 0.0 | 26340.0 | 51240.0 | 155284.8 | 20473073.0 |

## Sales workbook columns (check for leakage in Part 4)
BOROUGH, NEIGHBORHOOD, BUILDING CLASS CATEGORY, TAX CLASS AT PRESENT, BLOCK, LOT, EASE-MENT, BUILDING CLASS AT PRESENT, ADDRESS, APARTMENT NUMBER, ZIP CODE, RESIDENTIAL UNITS, COMMERCIAL UNITS, TOTAL UNITS, LAND SQUARE FEET, GROSS SQUARE FEET, YEAR BUILT, TAX CLASS AT TIME OF SALE, BUILDING CLASS AT TIME OF SALE, SALE PRICE, SALE DATE
