"""Unpack firmware files from vendor downloads.

Usage: python3 -I extract_firmware.py <source> <dest> <ext> [<ext> ...]
  e.g. extract_firmware.py /mnt/c/firmware-drop/UPS firmware/apc .nmc3 .enc

Looks at every file in <source> (the download folder; it is only read):
  - a file ending in one of <ext> is copied as is;
  - a .zip is searched for members ending in one of <ext>, also one level
    into members that are zip archives themselves (Schneider ships a
    self-extracting .exe that is a zip).
Each firmware file is written to <dest>/<its base name>.

Downloads are untrusted, so: only the base name of a member is used (no
paths), only the listed extensions are written, nothing is executed, and
oversized members are refused. An existing file of the same size is left
alone, so running this again changes nothing.

Prints one JSON line: {"extracted": [...], "present": [...]}.
"""
import io
import json
import os
import sys
import zipfile

MAX_MEMBER = 200 * 1024 * 1024        # 200 MB, far above any firmware file


def firmware_members(zf, exts, depth=0):
    """Yield (base name, bytes) for firmware files in zf, one level deep."""
    for info in zf.infolist():
        if info.is_dir() or info.file_size > MAX_MEMBER:
            continue
        base = os.path.basename(info.filename.replace("\\", "/"))
        if base.lower().endswith(exts):
            yield base, zf.read(info)
        elif depth == 0 and base.lower().endswith((".zip", ".exe")):
            data = zf.read(info)
            try:
                inner = zipfile.ZipFile(io.BytesIO(data))
            except zipfile.BadZipFile:
                continue                      # a real program, not an archive
            yield from firmware_members(inner, exts, depth + 1)


def found_files(source, exts):
    """Yield (base name, bytes) for every firmware file in the source folder."""
    for name in sorted(os.listdir(source)):
        path = os.path.join(source, name)
        if not os.path.isfile(path):
            continue
        if name.lower().endswith(exts) and os.path.getsize(path) <= MAX_MEMBER:
            with open(path, "rb") as f:
                yield name, f.read()
        elif name.lower().endswith(".zip"):
            with zipfile.ZipFile(path) as zf:
                yield from firmware_members(zf, exts)


def main():
    source, dest_dir = sys.argv[1], sys.argv[2]
    exts = tuple(e.lower() for e in sys.argv[3:])
    os.makedirs(dest_dir, mode=0o755, exist_ok=True)
    extracted, present = [], []
    for base, data in found_files(source, exts):
        dest = os.path.join(dest_dir, base)
        if os.path.exists(dest) and os.path.getsize(dest) == len(data):
            present.append(base)
            continue
        with open(dest, "wb") as f:
            f.write(data)
        os.chmod(dest, 0o644)
        extracted.append(base)
    print(json.dumps({"extracted": extracted, "present": present}))


if __name__ == "__main__":
    main()
