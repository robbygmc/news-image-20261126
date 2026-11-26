#!/usr/bin/env python3
"""Copy entry.png to MAKEFUN_OUTPUT_DIR after validating it.

Validation:
- File exists next to this script as entry.png
- PNG signature matches
- IHDR width and height are both 1024
- File size is at most 1 MiB (1048576 bytes)

After copying, the destination is verified byte-for-byte against
the source via SHA-256. Any failure exits non-zero with a message
on stderr. Output is deterministic: repeated runs produce identical
bytes.
"""

import hashlib
import os
import shutil
import struct
import sys
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_SIZE_BYTES = 1024 * 1024  # 1 MiB


def fail(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    sys.exit(1)


def main() -> None:
    script_dir = Path(__file__).resolve().parent
    source = script_dir / "entry.png"

    output_dir_raw = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not output_dir_raw:
        fail("MAKEFUN_OUTPUT_DIR environment variable is not set")

    output_dir = Path(output_dir_raw)
    destination = output_dir / "entry.png"

    if not source.is_file():
        fail(f"source file not found: {source}")

    size = source.stat().st_size
    if size > MAX_SIZE_BYTES:
        fail(
            f"entry.png is {size} bytes, exceeding the 1 MiB limit "
            f"({MAX_SIZE_BYTES} bytes)"
        )
    if size < 24:
        fail(f"entry.png is too small to be a valid PNG ({size} bytes)")

    with source.open("rb") as f:
        header = f.read(24)

    if header[:8] != PNG_SIGNATURE:
        fail("entry.png does not start with the PNG signature")

    ihdr_length = struct.unpack(">I", header[8:12])[0]
    ihdr_type = header[12:16]
    if ihdr_type != b"IHDR" or ihdr_length < 8:
        fail("entry.png is missing a valid IHDR chunk")

    width, height = struct.unpack(">II", header[16:24])
    if width != EXPECTED_WIDTH or height != EXPECTED_HEIGHT:
        fail(
            f"entry.png dimensions are {width}x{height}, "
            f"expected {EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )

    source_bytes = source.read_bytes()
    source_hash = hashlib.sha256(source_bytes).hexdigest()

    output_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)

    destination_hash = hashlib.sha256(destination.read_bytes()).hexdigest()
    if destination_hash != source_hash:
        fail(
            "destination bytes differ from source after copy "
            f"(source sha256={source_hash}, destination sha256={destination_hash})"
        )

    print(
        f"entry.png copied to {destination} "
        f"({size} bytes, {width}x{height}, sha256={source_hash})"
    )


if __name__ == "__main__":
    main()
