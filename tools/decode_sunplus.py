#!/usr/bin/env python3
"""Decodifica el volcado SPI de 1 MiB del UTECH UMCD-220.

Formato observado en la imagen:
  - 0x00000-0x0003F : cabecera de 64 bytes en claro (no se transforma).
  - 0x00040-0x263FF : cuerpo codificado:
        * XOR 0xA5 en cada byte.
        * intercambio de las dos mitades de 4 bytes dentro de cada bloque
          de 8 bytes.
  - 0x26400-0xFFFFF : flash borrada (0xFF), se omite en la salida.

La cabecera cruda contiene el valor 0xA5 en el byte 0x06, que coincide con
la clave usada por el cuerpo.

Uso:
    python3 tools/decode_sunplus.py \
        firmware/utech_umcd-220_gd25q80_1MiB.bin \
        firmware/utech_umcd-220_decoded_0x26400.bin
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

XOR_KEY = 0xA5
HEADER_SIZE = 0x40
DATA_END = 0x26400

EXPECTED_RAW_SHA256 = (
    "7c82a370b0a9c9eb9a0fb112b571a8eea3dbb5d6cbde07e95c3febfdc319b3a4"
)
EXPECTED_DECODED_SHA256 = (
    "982ef0290771a334159f834354220bc75e0ae66ca9236dbdee2146d7262f8cb3"
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def decode_image(raw: bytes, end: int = DATA_END) -> bytes:
    """Devuelve la imagen decodificada (cabecera en claro + cuerpo)."""
    if end <= HEADER_SIZE or (end - HEADER_SIZE) % 8 != 0:
        raise ValueError(
            "El fin de datos debe ser > 0x40 y dejar un numero entero de "
            "bloques de 8 bytes desde 0x40"
        )
    if len(raw) < end:
        raise ValueError(
            f"La entrada tiene {len(raw)} bytes y se necesitan al menos {end}"
        )

    out = bytearray(raw[:end])
    for off in range(HEADER_SIZE, end, 8):
        first = raw[off : off + 4]
        second = raw[off + 4 : off + 8]
        out[off : off + 4] = bytes(b ^ XOR_KEY for b in second)
        out[off + 4 : off + 8] = bytes(b ^ XOR_KEY for b in first)
    return bytes(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Decodifica el volcado SPI del UTECH UMCD-220 (GD25Q80, 1 MiB)."
    )
    parser.add_argument("input", type=Path, help="volcado original (1 MiB)")
    parser.add_argument("output", type=Path, help="imagen decodificada de salida")
    parser.add_argument(
        "--end",
        type=lambda s: int(s, 0),
        default=DATA_END,
        help="fin de zona con datos, en bytes (por defecto 0x26400)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="sobrescribir la salida si ya existe",
    )
    args = parser.parse_args(argv)

    raw = args.input.read_bytes()
    raw_sha = sha256_bytes(raw)
    print(f"Entrada : {args.input} ({len(raw)} bytes, 0x{len(raw):X})")
    print(f"SHA-256 : {raw_sha}")
    if len(raw) == 0x100000:
        if raw_sha == EXPECTED_RAW_SHA256:
            print("Estado  : coincide con el volcado de referencia")
        else:
            print(
                "AVISO   : el SHA-256 no coincide con el volcado de referencia",
                file=sys.stderr,
            )
    else:
        print(
            "AVISO   : la entrada no mide 1 MiB; se decodificara hasta --end",
            file=sys.stderr,
        )

    decoded = decode_image(raw, args.end)
    dec_sha = sha256_bytes(decoded)
    print(f"Salida  : {len(decoded)} bytes (0x{len(decoded):X})")
    print(f"SHA-256 : {dec_sha}")
    if args.end == DATA_END:
        if dec_sha == EXPECTED_DECODED_SHA256:
            print("Estado  : la imagen decodificada coincide con la referencia")
        else:
            print(
                "AVISO   : SHA-256 decodificado distinto de la referencia",
                file=sys.stderr,
            )

    if args.output.exists() and not args.force:
        print(
            f"ERROR   : {args.output} ya existe (use --force para sobrescribir)",
            file=sys.stderr,
        )
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(decoded)
    print(f"Escrito : {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
