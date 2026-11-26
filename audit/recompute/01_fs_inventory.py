"""Filesystem inventory for Sports RocketGT. Read-only. Writes JSON to audit/recompute/."""
import os, json, time
from collections import Counter, defaultdict

ROOT = r"C:\Users\psand\Desktop\Sports RocketGT"
OUT = os.path.join(ROOT, "audit", "recompute", "fs_inventory.json")

DATA_EXT = {".db", ".sqlite", ".sqlite3", ".csv", ".json", ".zip", ".parquet", ".tsv",
            ".gz", ".xz", ".bz2", ".xlsx", ".xls", ".feather", ".arrow", ".npy", ".npz",
            ".h5", ".hdf5", ".pkl", ".pickle", ".jsonl", ".ndjson", ".txt", ".md", ".py"}

t0 = time.time()
by_ext = Counter()
by_ext_bytes = Counter()
dir_bytes = Counter()
dir_files = Counter()
files = []          # all data-extension files and anything >= 1 MB
small_counts = Counter()
n_total = 0
n_total_bytes = 0
skip_dirs = {".git", "__pycache__", ".mypy_cache", ".pytest_cache", "node_modules"}

for dirpath, dirnames, filenames in os.walk(ROOT, topdown=True, onerror=lambda e: None):
    dirnames[:] = [d for d in dirnames if d not in skip_dirs]
    for fn in filenames:
        p = os.path.join(dirpath, fn)
        try:
            st = os.stat(p)
        except OSError:
            continue
        n_total += 1
        n_total_bytes += st.st_size
        ext = os.path.splitext(fn)[1].lower()
        by_ext[ext] += 1
        by_ext_bytes[ext] += st.st_size
        rel = os.path.relpath(p, ROOT)
        top = rel.split(os.sep)[0]
        dir_bytes[top] += st.st_size
        dir_files[top] += 1
        if ext in DATA_EXT or st.st_size >= 1_000_000:
            files.append({"rel": rel, "bytes": st.st_size, "ext": ext,
                          "mtime": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(st.st_mtime))})
        else:
            small_counts[ext] += 1

files.sort(key=lambda x: -x["bytes"])

payload = {
    "root": ROOT,
    "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "total_files": n_total,
    "total_bytes": n_total_bytes,
    "total_gib": round(n_total_bytes / 1024**3, 2),
    "dir_bytes": {k: v for k, v in sorted(dir_bytes.items(), key=lambda x: -x[1])},
    "dir_files": dict(sorted(dir_files.items(), key=lambda x: -x[1])),
    "ext_counts": dict(by_ext.most_common()),
    "ext_bytes": {k: v for k, v in sorted(by_ext_bytes.items(), key=lambda x: -x[1])},
    "small_file_counts": dict(small_counts.most_common()),
    "listed_files": files,
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(payload, f, indent=1)
print(f"files={n_total} bytes={n_total_bytes} listed={len(files)} secs={time.time()-t0:.1f}")
print("TOP DIRS:")
for k, v in sorted(dir_bytes.items(), key=lambda x: -x[1])[:12]:
    print(f"  {k:20s} {v/1024**3:8.2f} GiB {dir_files[k]:8d} files")
print("TOP EXT by bytes:")
for k, v in sorted(by_ext_bytes.items(), key=lambda x: -x[1])[:14]:
    print(f"  {k or '(none)':10s} {v/1024**3:8.2f} GiB n={by_ext[k]}")
