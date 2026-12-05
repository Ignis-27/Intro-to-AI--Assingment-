# Glossary — Queens "above ZIP median" project (A3–A5)

Shared vocabulary for every assignment. Use these terms exactly; if code or notes disagree with this file, this file wins (or update it first).

| Term | Meaning |
|---|---|
| **Sale** | One row of the NYC Dept. of Finance annualized sales workbook (Queens, 2024 or 2025). |
| **BBL** | Borough-Block-Lot id. Queens borough code = 4. `BBL = 4·10⁹ + block·10⁴ + lot`. Join key between sales and PLUTO. |
| **PLUTO** | NYC City Planning lot-level dataset, version **24v2** (released May 2024). Source of ZIP and property features. |
| **Matched lot** | A sale whose BBL exists in PLUTO 24v2. |
| **Valid ZIP** | PLUTO `zipcode` present and a 5-digit number. |
| **Eligible sale** | Building class category **01, 02, or 03** (one-, two-, three-family) **and** sale price **≥ $10,000** **and** matched lot with a valid ZIP. |
| **Target sale** | An eligible **2025** sale that gets a label. |
| **Comparison window** | The 12 months **ending the day before** the target sale's date (same-day sales excluded). |
| **Comparison sales** | Eligible sales (2024 or 2025) in the **same ZIP** whose date falls in the comparison window. |
| **Comparison median** | Median sale price of the comparison sales. |
| **Minimum comparisons** | 20. A target sale with fewer than 20 comparison sales is **skipped** (no label). |
| **Label** | `1` if target price **>** comparison median; `0` if **≤** (ties are 0). |
| **Share of 1s** | Fraction of labeled target sales with label 1 (class balance). |
| **Development period** | Target sales dated Jan–Jun 2025. Used for CV and tuning. |
| **Holdout period** | Target sales dated Jul–Dec 2025. Used **once** for final evaluation. |
| **Prediction-time feature** | A feature buildable from only an **address + proposed sale date** (plus PLUTO and past sales). Anything else is leakage. |
| **Leakage** | Using information not available at prediction time (e.g. the sale's own price or post-sale fields). |
