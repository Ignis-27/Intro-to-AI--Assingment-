"""How often does address lookup find the sale's own lot? Evidence for A5.md Part 3.

Input: a CSV with ADDRESS, ZIP CODE, bbl for the labelled 2025 sales (one row per lot). It is exported
with the A4 venv, because reading the sales xlsx needs openpyxl, which serving does not:
    cd ../assignment-4
    .venv\\Scripts\\python -c "import pandas as pd; from src.data import *; s=load_sales_xlsx(RAW_DIR/'2025_queens.xlsx'); s=s[s.category_code.isin(ELIGIBLE_CATEGORIES)]; lab=pd.read_pickle('data/processed/labelled.pkl'); s=s[s.bbl.isin(lab.bbl.astype('int64'))].drop_duplicates('bbl'); s[['ADDRESS','ZIP CODE','bbl']].astype(str).to_csv('../assignment-5/data/sales_addr.csv', index=False)"
Then from assignment-5/:
    .venv\\Scripts\\python -m checks.lookup_coverage data\\sales_addr.csv
"""

import sys
from collections import Counter

import pandas as pd

from app.main import build_service
from app.service import PredictError


def main(path: str) -> None:
    s = pd.read_csv(path, dtype=str)
    svc = build_service()
    out = Counter()
    for a, z, b in zip(s["ADDRESS"], s["ZIP CODE"], s["bbl"]):
        text = f"{a}, Queens, NY {z}" if str(z).isdigit() and len(z) == 5 else str(a)
        try:
            out["right_lot" if str(svc.find_lot(text)["bbl"]) == str(b) else "wrong_lot"] += 1
        except PredictError as e:
            out[e.code] += 1
    n = sum(out.values())
    for k, v in out.most_common():
        print(f"{k:20s} {v:5d}  {v / n:6.1%}")


if __name__ == "__main__":
    main(sys.argv[1])
