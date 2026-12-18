# A5 stage: FastAPI serving

Brief: https://github.com/bipin-a/aidi-1100-2026/blob/main/Assignments/Assignment5.md
Start note: `../docs/handoff/2026-12-10-a4-wrapup-a5-start.md`

## Decisions (user-approved 2026-12-18, all ★ defaults)
1. **Lookup:** PLUTO `address` with normalization, ZIP optional; no Geoclient.
2. **Response:** no `comparison_median` or `comparison_sales` (listed as an A3 change).
3. **Sale dates:** 2025-01-01 to 2026-12-31; 2026 dates get a warning.
4. **Scope:** lots that aren't 1–3 family homes get 422 `outside_model_scope`.
5. **Storage:** Parquet, upserted by BBL; rejects go to a CSV.
6. **Docker:** the model and imported data are copied into the image.
7. **A2 app:** not in this repo, so the FastAPI app is new, in `app/main.py`.

## Steps
- [x] Copy the A4 artifacts and create the venv (sklearn 1.9.1 pinned).
- [x] ETL with the data contract, rejects file and upsert (`app/etl.py`, `app/contract.py`).
- [x] Address lookup (`app/address.py`, `app/lots.py`); coverage check is `checks/lookup_coverage.py`.
- [x] Service and `/predict` (`app/service.py`, `app/main.py`).
- [x] Tests: parity, endpoint, contract (46 passing).
- [x] `A5.md` (Parts 1–5).
- [x] `docker build` / `docker run` (2026-12-18, Docker 29.10.2). In the container, `/health` and all 5 acceptance requests matched `A5.md` exactly; it runs as the non-root user `api` and reports healthy.
- [ ] Recording, 8 minutes or less: import with the bad record, start the container, `/predict` with a good address and a problem address, and run the tests.
