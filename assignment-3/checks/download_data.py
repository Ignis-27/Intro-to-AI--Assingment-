"""Download the three public A3 data files into data/raw/ (git-ignored).

Usage (from assignment-3/):  python -m checks.download_data
No API keys are needed. Existing files are never overwritten.
"""

from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"

SOURCES: dict[str, str] = {
    "2024_queens.xlsx": "https://home4.nyc.gov/assets/finance/downloads/pdf/rolling_sales/annualized-sales/2024/2024_queens.xlsx",
    "2025_queens.xlsx": "https://home4.nyc.gov/assets/finance/downloads/pdf/rolling_sales/annualized-sales/2025/2025_queens.xlsx",
    "nyc_pluto_24v2_csv.zip": "https://s-media.nyc.gov/agencies/dcp/assets/files/zip/data-tools/bytes/pluto/nyc_pluto_24v2_csv.zip",
}
ALLOWED_HOSTS = {"home4.nyc.gov", "s-media.nyc.gov"}
USER_AGENT = "aidi-1100-a3-data-check/1.0"
TIMEOUT_S = 120
CHUNK = 1 << 20


def _check_url(url: str) -> None:
    u = urlparse(url)
    if u.scheme != "https" or u.hostname not in ALLOWED_HOSTS:
        raise ValueError(f"Refusing to download from unexpected URL: {url}")


def fetch_to_file(url: str, dest: Path) -> None:
    """Stream url to dest via a .part file; only https on the official NYC hosts."""
    _check_url(url)
    tmp = dest.with_name(dest.name + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
        _check_url(resp.geturl())  # also validate after redirects
        with open(tmp, "wb") as f:
            while chunk := resp.read(CHUNK):
                f.write(chunk)
    tmp.replace(dest)


def download_all(out_dir: Path = RAW_DIR, fetch: Callable[[str, Path], None] = fetch_to_file) -> dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    result: dict[str, str] = {}
    for name, url in SOURCES.items():
        dest = out_dir / name
        if dest.exists() and dest.stat().st_size > 0:
            result[name] = "skipped (exists)"
            continue
        fetch(url, dest)
        result[name] = "downloaded"
    return result


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(CHUNK):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    result = download_all()
    for name, status in result.items():
        p = RAW_DIR / name
        print(f"{status:18} {name:26} {p.stat().st_size / 1e6:8.1f} MB  sha256={_sha256(p)[:16]}...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
