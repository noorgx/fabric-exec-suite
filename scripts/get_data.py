"""Download and unpack SQLBI's Contoso V2 sample data (MIT). Default 100K orders (CI); --size 1m for the scale run."""

import argparse
import pathlib
import urllib.request

import py7zr

BASE = "https://github.com/sql-bi/Contoso-Data-Generator-V2-Data/releases/download/ready-to-use-data"

p = argparse.ArgumentParser()
p.add_argument("--size", choices=["10k", "100k", "1m"], default="100k")
p.add_argument("--out", default="data/landing")
a = p.parse_args()
out = pathlib.Path(a.out) / a.size
if (out / "sales.csv").exists():
    print(f"already there: {out}")
else:
    out.mkdir(parents=True, exist_ok=True)
    archive = out.parent / f"csv-{a.size}.7z"
    if not archive.exists():
        urllib.request.urlretrieve(f"{BASE}/csv-{a.size}.7z", archive)  # noqa: S310 - fixed https URL
    with py7zr.SevenZipFile(archive) as z:
        z.extractall(out.parent / f"_{a.size}")
    for f in (out.parent / f"_{a.size}").rglob("*.csv"):
        f.replace(out / f.name)
    print(f"unpacked to {out}: {sorted(x.name for x in out.glob('*.csv'))}")
