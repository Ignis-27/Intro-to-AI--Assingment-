"""Tests for checks.download_data — no network access."""

import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlparse

from checks import download_data as dd


class TestSources(unittest.TestCase):
    def test_sources_are_https_on_official_nyc_hosts(self):
        for name, url in dd.SOURCES.items():
            u = urlparse(url)
            self.assertEqual(u.scheme, "https", name)
            self.assertIn(u.hostname, dd.ALLOWED_HOSTS, name)
            self.assertEqual(Path(u.path).name, name)

    def test_three_expected_files(self):
        self.assertEqual(
            set(dd.SOURCES), {"2024_queens.xlsx", "2025_queens.xlsx", "nyc_pluto_24v2_csv.zip"}
        )


class TestDownload(unittest.TestCase):
    def test_skips_existing_and_fetches_missing(self):
        calls = []

        def fake_fetch(url, dest):
            calls.append(url)
            dest.write_bytes(b"x")

        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            (out / "2024_queens.xlsx").write_bytes(b"already here")
            result = dd.download_all(out, fetch=fake_fetch)
            self.assertEqual(result["2024_queens.xlsx"], "skipped (exists)")
            self.assertEqual(result["2025_queens.xlsx"], "downloaded")
            self.assertEqual(len(calls), 2)
            self.assertEqual((out / "2024_queens.xlsx").read_bytes(), b"already here")

    def test_rejects_url_on_unexpected_host(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                dd.fetch_to_file("https://example.com/2024_queens.xlsx", Path(d) / "f")


if __name__ == "__main__":
    unittest.main()
