"""Check the OTTO train archive in one pass.

Reads the single member of the zip, lets zipfile check its CRC-32,
counts lines (one line = one session) and computes the SHA-256 of the
uncompressed JSONL. Prints one JSON object.

Usage: python -I scripts/verify_otto_zip.py data/otto/otto-recsys-train.zip
"""
import hashlib
import json
import sys
import time
import zipfile

path = sys.argv[1]
start = time.time()
with zipfile.ZipFile(path) as z:
    names = z.namelist()
    if len(names) != 1:
        sys.exit(f"expected one member, found {names}")
    info = z.getinfo(names[0])
    h = hashlib.sha256()
    lines = 0
    size = 0
    last = b""
    # zipfile raises BadZipFile at the end if the CRC-32 does not match.
    with z.open(info) as f:
        while True:
            block = f.read(16 << 20)
            if not block:
                break
            h.update(block)
            lines += block.count(b"\n")
            size += len(block)
            last = block[-1:]
if last != b"\n" and size:
    lines += 1  # last line without a newline
print(json.dumps({
    "member": info.filename,
    "uncompressed_bytes": size,
    "expected_uncompressed_bytes": info.file_size,
    "crc_ok": True,
    "lines": lines,
    "sha256_uncompressed": h.hexdigest(),
    "seconds": round(time.time() - start, 1),
}))
