#!/usr/bin/env python3
"""Verifica hashes y estructura basica de los binarios del repositorio.

Uso:
    python3 tools/verify_dump.py
    python3 tools/verify_dump.py --raw ruta/al/volcado.bin --decoded ruta/decoded.bin
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import math
import sys
from pathlib import Path

from decode_sunplus import (
    DATA_END,
    EXPECTED_DECODED_SHA256,
    EXPECTED_RAW_SHA256,
    HEADER_SIZE,
    decode_image,
)

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW = ROOT / "firmware" / "utech_umcd-220_gd25q80_1MiB.bin"
DEFAULT_DECODED = ROOT / "firmware" / "utech_umcd-220_decoded_0x26400.bin"
FLASH_SIZE = 0x100000


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def entropy(data: bytes) -> float:
    n = len(data)
    if n == 0:
        return 0.0
    counts = collections.Counter(data)
    value = -sum((c / n) * math.log2(c / n) for c in counts.values())
    return 0.0 if value == 0 else value


def check(label: str, ok: bool, detail: str = "") -> bool:
    status = "OK" if ok else "FALLO"
    print(f"[{status:5s}] {label}" + (f" -- {detail}" if detail else ""))
    return ok


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verifica el volcado y su decodificacion.")
    parser.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--decoded", type=Path, default=DEFAULT_DECODED)
    args = parser.parse_args(argv)

    ok = True
    raw = args.raw.read_bytes()
    decoded = args.decoded.read_bytes()

    raw_sha = sha256_bytes(raw)
    dec_sha = sha256_bytes(decoded)

    ok &= check("Tamano del volcado = 1 MiB", len(raw) == FLASH_SIZE, f"{len(raw)} bytes")
    ok &= check(
        "SHA-256 del volcado",
        raw_sha == EXPECTED_RAW_SHA256,
        raw_sha,
    )
    ok &= check(
        "Tamano de la imagen decodificada",
        len(decoded) == DATA_END,
        f"{len(decoded)} bytes (0x{len(decoded):X})",
    )
    ok &= check(
        "SHA-256 de la imagen decodificada",
        dec_sha == EXPECTED_DECODED_SHA256,
        dec_sha,
    )
    ok &= check(
        "Cabecera 0x00-0x3F preservada en claro",
        decoded[:HEADER_SIZE] == raw[:HEADER_SIZE],
    )

    recomputed = decode_image(raw)
    ok &= check(
        "Decodificacion reproducible",
        recomputed == decoded,
        "coincide byte a byte con el archivo del repositorio",
    )

    tail = raw[DATA_END:]
    ok &= check(
        "Cola 0x26400-0xFFFFF borrada (todo 0xFF)",
        all(b == 0xFF for b in tail),
        f"{len(tail)} bytes",
    )
    last_non_ff = max(i for i, b in enumerate(raw) if b != 0xFF)
    ok &= check(
        "Ultimo byte no-FF en 0x263FF",
        last_non_ff == 0x263FF,
        f"0x{last_non_ff:05X}",
    )

    blocks = [raw[i : i + 4096] for i in range(0, len(raw), 4096)]
    unique_blocks = len(set(blocks))
    all_ff_blocks = sum(1 for b in blocks if b == b"\xff" * 4096)
    all_00_blocks = sum(1 for b in blocks if b == b"\x00" * 4096)
    ok &= check("Bloques 4 KiB unicos (de 256)", unique_blocks == 40, str(unique_blocks))
    ok &= check("Bloques 4 KiB todo 0xFF", all_ff_blocks == 217, str(all_ff_blocks))
    ok &= check("Bloques 4 KiB todo 0x00", all_00_blocks == 0, str(all_00_blocks))

    counts = collections.Counter(raw)
    print()
    print("Resumen:")
    print(f"  Volcado       : {len(raw)} bytes, H={entropy(raw):.4f} bits/byte")
    print(f"  Zona con datos: 0x00000-0x263FF (0x26400 = 156672 bytes)")
    print(f"  Payload alto  : 0x1A00-0x263FF (150016 bytes), H={entropy(raw[0x1A00:0x26400]):.4f}")
    print(
        f"  Bytes 0xFF    : {counts[0xFF]} ({counts[0xFF]/len(raw)*100:.4f} %), "
        f"0x00: {counts[0]} ({counts[0]/len(raw)*100:.4f} %)"
    )
    print()
    if ok:
        print("RESULTADO: verificacion completa correcta.")
        return 0
    print("RESULTADO: hay verificaciones fallidas.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
