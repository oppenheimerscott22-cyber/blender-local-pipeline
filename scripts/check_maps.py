"""Read-only PNG audit. Relative manifest paths are resolved under ROOT.

UTF-8 CSV columns: Folder,Name,SHA256; optional Width,Height,Bytes.
Dimensions may be omitted only for the three named legacy folders.
--decode requires Pillow and loads one image at a time, capped at 8192² pixels.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import stat
import struct
import sys
import zlib


LEGACY = {"Proxy2K": 2048, "Work8K": 8192, "Master16K": 16384}
PIXEL_LIMIT = 8192 ** 2
DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def local_file(root, name):
    # Validate both separators even on Unix; reject ambiguous Windows names.
    parts = name.replace("\\", "/").split("/")
    path = root
    for part in parts:
        if (not part or part.endswith((".", " ")) or re.search(r'[<>:"|?*\x00-\x1f]', part)
                or re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])", part.split(".")[0])):
            raise ValueError("Invalid relative path: " + name)
        path /= part
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
            raise ValueError("Link or reparse point: " + name)
    if not stat.S_ISREG(info.st_mode) or not path.resolve(strict=True).is_relative_to(root):
        raise ValueError("Expected a regular file inside ROOT: " + name)
    return path


def expected(row, key, fallback=None):
    value = (row.get(key) or "").strip()
    if not value and fallback is not None:
        return fallback
    if not re.fullmatch("[0-9]+", value) or int(value) <= 0:
        raise ValueError("Missing or invalid " + key)
    return int(value)


def audit_png(path, row, image):
    digest = row["SHA256"].strip().lower()
    if not re.fullmatch("[a-f0-9]{64}", digest):
        raise ValueError("Invalid SHA256")
    fallback = LEGACY.get(row["Folder"])
    size = expected(row, "Width", fallback), expected(row, "Height", fallback)
    before = path.stat()
    if (row.get("Bytes") or "").strip() and expected(row, "Bytes") != before.st_size:
        raise ValueError(f"Bytes mismatch: observed {before.st_size}")
    with path.open("rb") as f:
        head = f.read(33)
        if len(head) != 33 or head[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
            raise ValueError("Invalid PNG signature or IHDR")
        w, h, depth, kind, compression, filtering, interlace, crc = struct.unpack(">IIBBBBBI", head[16:])
        if (zlib.crc32(head[12:29]) != crc or not (0 < w < 2**31 and 0 < h < 2**31)
                or depth not in DEPTHS.get(kind, ()) or compression or filtering or interlace > 1):
            raise ValueError("Invalid IHDR data or CRC")
        if (w, h) != size:
            raise ValueError(f"Expected {size[0]}x{size[1]}, observed {w}x{h}")
        if image and (w * h > PIXEL_LIMIT or before.st_size > 512 * 1024**2):
            raise ValueError("Decode limit exceeded: 8192 squared pixels or 512 MiB; rerun without --decode")
        sha = hashlib.sha256(head)
        for block in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(block)
        if sha.hexdigest() != digest:
            raise ValueError("SHA256 mismatch")
        if image:
            f.seek(0)
            with image.open(f, formats=["PNG"]) as im:
                if im.size != size or getattr(im, "is_animated", False):
                    raise ValueError("Expected a static PNG of the listed size")
                im.load()
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError("File changed during audit")


def main():
    parser = Parser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--manifest", default="Textures.csv", help="CSV under ROOT")
    parser.add_argument("--expect-count", type=int)
    parser.add_argument("--decode", action="store_true", help="Decode static PNGs using Pillow")
    args = parser.parse_args()
    if args.expect_count is not None and args.expect_count < 1:
        raise ValueError("--expect-count must be positive")
    root = args.root.resolve(strict=True)
    manifest = Path(args.manifest)
    csv_path = local_file(root, str(manifest.relative_to(root)) if manifest.is_absolute() else args.manifest)
    image = None
    if args.decode:
        from PIL import Image as image
    seen, errors = set(), []
    total = passed = 0
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        fields = reader.fieldnames or []
        if not {"Folder", "Name", "SHA256"} <= set(fields) or len(set(fields)) != len(fields):
            raise ValueError("Missing Folder,Name,SHA256 or duplicate CSV columns")
        for row in reader:
            total += 1
            name = ""
            try:
                if None in row or None in row.values():
                    raise ValueError("Incomplete row or unexpected extra columns")
                name = row["Folder"] + "/" + row["Name"] if row["Folder"] else row["Name"]
                key = name.replace("\\", "/").casefold()
                if key in seen:
                    raise ValueError("Duplicate path")
                seen.add(key)
                path = local_file(root, name)
                audit_png(path, row, image)
                passed += 1
            except Exception as exc:
                errors.append(dict(line=reader.line_num, path=name, error=str(exc)))
    if not total:
        errors.append(dict(error="Empty manifest"))
    if args.expect_count is not None and args.expect_count != total:
        errors.append(dict(error=f"Expected {args.expect_count} rows, observed {total}"))
    return dict(ok=not errors, manifest=str(csv_path), rows=total, passed=passed,
                decode=args.decode, errors=errors)


if __name__ == "__main__":
    try:
        report = main()
        code = 0 if report["ok"] else 1
    except Exception as exc:
        report = dict(ok=False, errors=[dict(error=str(exc))])
        code = 2
    print(json.dumps(report, ensure_ascii=True, indent=2))
    sys.exit(code)
