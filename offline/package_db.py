"""Package a built DB for Cloud Storage and write data/DB_VERSION (D-016, D-050).

Usage: python3 offline/package_db.py data/build/lca-fy2026-v1.db
Writes data/build/lca-fy2026-v1.db.gz (gzip, no timestamp in the header, so the same DB gives the same
file) and data/DB_VERSION with the object name and the SHA-256 of the UNCOMPRESSED database, which is
what cloudbuild.yaml checks after it copies and unzips the object.
"""
import gzip
import hashlib
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(db_path):
    gz_path = db_path + ".gz"
    with open(db_path, "rb") as src, open(gz_path, "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=6, mtime=0) as dst:
            shutil.copyfileobj(src, dst, 1 << 20)
    digest = sha256(db_path)
    obj = os.path.basename(gz_path)
    with open(os.path.join(ROOT, "data", "DB_VERSION"), "w") as f:
        f.write("# Written by offline/package_db.py. cloudbuild.yaml copies gs://<bucket>/<object>,\n"
                "# unzips it to data/lca.db, and fails the build unless its SHA-256 matches.\n"
                f"object: {obj}\nsha256: {digest}\nbytes: {os.path.getsize(db_path)}\n")
    print(f"{gz_path}: {os.path.getsize(gz_path):,} bytes (db {os.path.getsize(db_path):,} bytes)")
    print(f"gz sha256 {sha256(gz_path)}")
    print(open(os.path.join(ROOT, "data", "DB_VERSION")).read())


if __name__ == "__main__":
    main(sys.argv[1])
