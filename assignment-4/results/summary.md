# CV results (Jan–Jun only)

| Run | Model | Changes from | One change | CV ROC-AUC (mean ± sd) | CV Brier | Cut-off |
|---|---|---|---|---|---|---|
| `b0_baseline_zip` | zip_baseline | — | — | 0.4848 ± 0.0233 | 0.2598 | 0.314 |
| `c1_lr` | logistic_regression | b0_baseline_zip | model family -> logistic regression | 0.7060 ± 0.0060 | 0.2174 | 0.481 |
| `c2_rf` | random_forest | c1_lr | model family -> random forest | 0.7055 ± 0.0131 | 0.2163 | 0.496 |
| `c3_rf_no_month` | random_forest | c2_rf | feature set -> drop sale_month | 0.7103 ± 0.0127 | 0.2151 | 0.485 |
| `c4_lr_no_clip` | logistic_regression | c1_lr | preprocessing -> no clipping | 0.6962 ± 0.0168 | 0.2227 | 0.490 |
| `c5_rf_balanced` | random_forest | c2_rf | class weights -> balanced | 0.7038 ± 0.0133 | 0.2177 | 0.453 |

Per-fold ROC-AUC (validation month 2→6):

- `b0_baseline_zip`: 0.493, 0.494, 0.519, 0.463, 0.454
- `c1_lr`: 0.704, 0.702, 0.715, 0.710, 0.698
- `c2_rf`: 0.691, 0.698, 0.698, 0.728, 0.712
- `c3_rf_no_month`: 0.693, 0.701, 0.710, 0.729, 0.719
- `c4_lr_no_clip`: 0.679, 0.684, 0.722, 0.710, 0.686
- `c5_rf_balanced`: 0.688, 0.698, 0.697, 0.727, 0.709
