# NHS A&E Attendance & Performance Analysis (England, 2010–2026)

## Overview
Analysis of NHS England Accident & Emergency attendance and performance data at national level, covering August 2010 to April 2026 — 186 months of real government data across 17 financial years.

**Data Source:** [NHS England — Monthly A&E Attendances and Emergency Admissions](https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/)
**File:** Monthly-AE-Time-Series-August2010-to-April2026.xls (Activity + Performance sheets merged on Period)

> **Note:** Pre-June 2015 figures are estimates apportioned from weekly data by NHS England. Direct monthly counts begin from June 2015. This is documented in the NHS England data notes and does not affect the validity of trend analysis.

## Questions Answered
- Is England meeting the NHS 95% four-hour A&E target?
- How has performance changed across 15+ years?
- What is the seasonal effect on A&E performance?
- How did COVID-19 impact attendances and performance?
- Are 12-hour breaches getting worse over time?
- Is there a statistical link between serious caseload and four-hour performance?

## Dataset
- **186 rows × 20 columns** (post-merge, pre-feature engineering)
- National England level — Activity and Performance sheets merged
- Monthly data: August 2010 → April 2026
- 17 financial years: 2010/11 → 2026/27

## Project Structure
```
nhs-ae-pandas-numpy/
│
├── data/
│   └── Monthly-AE-Time-Series-August2010-to-April2026.xls
│
├── outputs/
│   ├── nhs_ae_enriched.csv
│   ├── nhs_annual_summary.csv
│   ├── nhs_fy_summary.csv
│   ├── nhs_year_quarter_pivot.csv
│   ├── nhs_attendance_long_format.csv
│   └── nhs_fy_quarter_multiindex.csv
│
├── nhs_ae_analysis.py
├── requirements.txt
└── README.md
```

## How to Run
```bash
pip install -r requirements.txt
python nhs_ae_analysis.py
```

## Key Findings

### 1. England met the 95% target consistently in the early 2010s — then stopped
- **38 out of 186 months** (20.4%) met the 95% four-hour target
- Almost all of those 38 months are between 2010 and 2014
- Since 2015/16, meeting the target has become increasingly rare
- The overall mean across 186 months is **85.50%** — 9.5 percentage points below target

### 2. Long-term decline — from best to worst in 12 years

| Year | Avg 4hr Performance |
|------|-------------------|
| 2010 | 96.01% |
| 2011 | 96.81% ← best year |
| 2012 | 96.24% |
| 2013 | 95.41% |
| 2014 | 94.39% |
| 2015 | 92.96% |
| 2016 | 89.17% |
| 2017 | 88.97% |
| 2018 | 87.98% |
| 2019 | 84.69% |
| 2020 | 86.88% |
| 2021 | 79.19% |
| 2022 | 71.17% ← worst year |
| 2023 | 72.16% |
| 2024 | 73.41% |
| 2025 | 74.73% |

### 3. Best and worst months on record
- **Best:** July 2011 — **97.59%**
- **Worst:** December 2022 — **65.20%** (statistical outlier, z-score = -2.20)
- The gap between best and worst is **32.39 percentage points** across the dataset

### 4. COVID-19 created a temporary improvement followed by record lows
- Attendances collapsed in April 2020 to **916,575** — the lowest month in the dataset
- Performance rose temporarily to **93.51%** in May 2020 — fewer patients, same staff
- From mid-2021 performance crashed as demand rebounded with a depleted system
- 2022 became the worst year on record at **71.17%** average

### 5. 12-hour breaches have risen from near zero to half a million per year

| Financial Year | Total 12hr Breaches |
|---------------|-------------------|
| 2010/11 | 38 |
| 2015/16 | 1,013 |
| 2018/19 | 3,262 |
| 2021/22 | 98,564 |
| 2022/23 | 410,092 |
| 2023/24 | 439,411 |
| 2024/25 | 532,451 |

Average 12hr breaches per 1,000 Type 1 attendances across the dataset: **8.32** (NHS target: 0)

### 6. Winter pressure is real and consistent
- Winter months (Nov–Mar) avg: **84.28%**
- Non-winter months avg: **86.42%**
- Best month on average: **May (87.33%)**
- Worst month on average: **December (83.27%)**

### 7. Pre-COVID performance was never fully recovered
| Era | Avg Performance | Months |
|-----|----------------|--------|
| Pre-COVID | 91.75% | 112 |
| Post-COVID | 76.03% | 74 |

Gap of **15.72 percentage points** — as of April 2026, performance has not returned to pre-COVID levels.

### 8. RAG status breakdown across all 186 months
- GREEN (95%+): **38 months — 20.4%** (almost all pre-2015)
- AMBER (90–95%): **40 months — 21.5%**
- RED (below 90%): **108 months — 58.1%**

### 9. Gap to NHS 95% target
| Gap Category | Months |
|-------------|--------|
| At/Above Target (GREEN) | 38 |
| 0–5% Below | 40 |
| 5–10% Below | 33 |
| 10%+ Below | 75 |

75 months — **40% of the entire dataset** — are more than 10 percentage points below target.

### 10. Slight recent recovery but still far below seasonal benchmarks
- 12-month rolling average as of April 2026: ~**75%**
- Each recent month is still **5–7 percentage points below its historical seasonal benchmark**
- Year-on-year change in recent months is marginally positive (+2pp) but recovery is slow

## Author
**Tanvir Ahmed Ifti**
BSc (Hons) Data Science & Artificial Intelligence
University of East London
