#!/usr/bin/env python3
"""Genera mapas de entropia por bloques de 64 KiB y 4 KiB.

Uso:
    python3 tools/entropy_map.py \
        firmware/utech_umcd-220_gd25q80_1MiB.bin \
        analysis
"""
from __future__ import annotations

import argparse
import collections
import csv
import math
from pathlib import Path


def entropy(data: bytes) -> float:
    n = len(data)
    if n == 0:
        return 0.0
    counts = collections.Counter(data)
    value = -sum((c / n) * math.log2(c / n) for c in counts.values())
    return 0.0 if value == 0 else value


def write_4k(input_path: Path, output_dir: Path, data: bytes) -> None:
    rows = []
    for off in range(0, len(data), 4096):
        block = data[off : off + 4096]
        counts = collections.Counter(block)
        rows.append(
            {
                "offset_hex": f"0x{off:05X}",
                "size": len(block),
                "entropy_bits_per_byte": f"{entropy(block):.4f}",
                "unique_bytes": len(counts),
                "count_00": counts.get(0x00, 0),
                "count_ff": counts.get(0xFF, 0),
                "all_ff": int(block == b"\xff" * len(block)),
                "all_00": int(block == b"\x00" * len(block)),
            }
        )
    out = output_dir / "entropy_4k.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Escrito {out} ({len(rows)} filas)")


def write_64k(input_path: Path, output_dir: Path, data: bytes) -> None:
    rows = []
    for off in range(0, len(data), 65536):
        block = data[off : off + 65536]
        counts = collections.Counter(block)
        sub4k = {
            block[i : i + 4096] for i in range(0, len(block), 4096)
        }
        rows.append(
            {
                "offset_hex": f"0x{off:05X}",
                "size": len(block),
                "entropy_bits_per_byte": f"{entropy(block):.4f}",
                "unique_bytes": len(counts),
                "count_00": counts.get(0x00, 0),
                "count_ff": counts.get(0xFF, 0),
                "unique_4k_blocks_in_block": len(sub4k),
            }
        )
    out = output_dir / "entropy_64k.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Escrito {out} ({len(rows)} filas)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Genera CSV de entropia por bloques.")
    parser.add_argument("input", type=Path, help="volcado original de 1 MiB")
    parser.add_argument("output_dir", type=Path, help="directorio de salida")
    args = parser.parse_args()

    data = args.input.read_bytes()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_64k(args.input, args.output_dir, data)
    write_4k(args.input, args.output_dir, data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
