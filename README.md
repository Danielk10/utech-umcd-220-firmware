# UTECH UMCD-220 — Firmware SPI GD25Q80 (1 MiB)

Volcado completo y documentado de la memoria flash SPI **GigaDevice GD25Q80 (1 MiB)** de un sistema de audio con CD **UTECH UMCD-220**, junto con la imagen decodificada, el mapa de regiones, el desensamblado del código de arranque MIPS32 y herramientas de verificación reproducibles. Pensado para técnicos de reparación e ingenieros que necesiten restaurar el equipo, comparar volcados o estudiar el firmware.

- **Repositorio:** <https://github.com/Danielk10/utech-umcd-220-firmware>
- **Archivo original recibido:** `firmware_radio.bin` (también referido como `bios.bin`)
- **Binario para grabar en la flash:** `firmware/utech_umcd-220_gd25q80_1MiB.bin` (1 MiB)
- **Imagen de análisis:** `firmware/utech_umcd-220_decoded_0x26400.bin` (solo estudio; **no programar**)

## Veredicto rápido

**A — Firmware completo y estructuralmente íntegro (volcado válido)**, con una salvedad importante: el payload propietario de alta entropía (`0x1A00-0x263FF`, 150 016 bytes) no pudo descomprimirse ni validarse contra un checksum conocido. El resto del volcado (cabecera, cadenas, código de arranque MIPS32 y tablas) decodifica de forma coherente y termina limpiamente en la frontera `0x263FF/0x26400`.

| Opción | Diagnóstico | Evidencia resumida |
| --- | --- | --- |
| **A** | **Soportado: firmware completo y estructuralmente íntegro** | Tamaño exacto de 1 MiB; cabecera, código MIPS32 y tablas coherentes; cola borrada limpia en `0x26400-0xFFFFF`; sin patrones de lectura defectuosa. Salvedad: payload propietario sin validar. |
| **B** | Descartado para este chip | No hay región NVRAM/configuración en este volcado: `0x26400-0xFFFFF` es 100 % `0xFF`; los últimos 64 KiB (`0xF0000-0xFFFFF`) son 100 % `0xFF`. |
| **C** | No soportado para el bootloader | El código de arranque y las tablas en `0x40-0x19FF` decodifican de forma coherente; no hay evidencia de corrupción en esa zona. La integridad interna del payload no es verificable sin patrón conocido. |
| **D** | No soportado | Tamaño exacto, cola `0xFF` limpia, último byte no-`FF` en `0x263FF`, ningún bloque 4 KiB todo `00`, entropía uniforme en el payload. Buena práctica pendiente: leer dos veces y comparar SHA-256. |

**Lectura práctica:** si grabar la imagen cruda reproduce la misma pantalla azul congelada, el fallo apunta a hardware (contacto/soldadura de la flash SPI, alimentación, cristal, RAM/SoC u otro componente) o a un problema interno del payload no detectable con este único volcado. No hay evidencia de corrupción de NVRAM ni del bootloader en esta flash.

## Ficha del dispositivo y memoria

| Dato | Valor |
| --- | --- |
| Equipo | **UTECH UMCD-220**, sistema de audio con CD / radio-CD |
| Memoria flash | **GigaDevice GD25Q80**, SPI NOR, 8 Mbit = **1 MiB** = 1 048 576 bytes (`0x100000`) |
| Organización de la flash | 4 096 páginas de 256 B; 256 sectores de 4 KiB |
| CPU / arquitectura | **Sunplus MIPS32 little-endian**; el modelo exacto de SoC no aparece identificado en el volcado |
| RAM | Base `0x80000000`; referencias a `0x801Axxxx-0x801Dxxxx`; tamaño exacto no identificado |
| Mapa de la flash | Base enlazada `0x08000000`; alias KSEG0 `0x88000000`; alias KSEG1 `0xA8000000` |
| MMIO / referencias observadas | `0xBFFE8000`, `0xBFC00200`, tablas en `0x880019xx` y payload en `0x88001A00` |
| Zona con datos | `0x00000-0x263FF` = **156 672 bytes (153 KiB)** |
| Cola borrada | `0x26400-0xFFFFF` = **891 904 bytes (871 KiB)**, 100 % `0xFF` |

## Contenido del repositorio

| Ruta | Descripción |
| --- | --- |
| `firmware/utech_umcd-220_gd25q80_1MiB.bin` | Volcado crudo original de 1 MiB. **Es el archivo que se graba en la GD25Q80.** |
| `firmware/utech_umcd-220_decoded_0x26400.bin` | Imagen de análisis de 156 672 bytes: cabecera `0x00-0x3F` en claro + cuerpo `0x40-0x263FF` decodificado. **No programar directamente.** |
| `analysis/sha256sums.txt` | SHA-256 de ambos binarios para verificación con `sha256sum -c`. |
| `analysis/entropy_64k.csv` | Entropía y conteos por bloques de 64 KiB. |
| `analysis/entropy_4k.csv` | Entropía y conteos por bloques de 4 KiB (256 filas). |
| `analysis/resumen.json` | Resumen estructurado legible por máquina: hashes, regiones, entropía y veredicto. |
| `analysis/hexdump_header_0x0000-0x0040.txt` | Hexdump de la cabecera en claro de 64 bytes. |
| `analysis/strings.txt` | Cadenas imprimibles de la cabecera cruda y del área decodificada. |
| `analysis/disassembly_0x0040-0x19FF.txt` | Desensamblado MIPS32 little-endian con `llvm-objdump` (incluye bytes crudos y notas de lectura). |
| `docs/ANALISIS_TECNICO.md` | Informe técnico completo: metodología, evidencia por offset, pruebas y veredicto. |
| `tools/decode_sunplus.py` | Decodificador reproducible del volcado (cabecera en claro + cuerpo XOR `0xA5`/intercambio). |
| `tools/verify_dump.py` | Verificación de hashes, tamaños, bloques, cola `0xFF` y decodificación. |
| `tools/entropy_map.py` | Regenera los CSV de entropía de 4 KiB y 64 KiB. |
| `LICENSE`, `NOTICE.md` | Licencia MIT para scripts/documentación y aviso sobre derechos del firmware. |

## Binarios y hashes

| Archivo | Tamaño | SHA-256 | MD5 | CRC32 |
| --- | --- | --- | --- | --- |
| `utech_umcd-220_gd25q80_1MiB.bin` (crudo) | 1 048 576 B (`0x100000`) | `7c82a370b0a9c9eb9a0fb112b571a8eea3dbb5d6cbde07e95c3febfdc319b3a4` | `751d2302731e0694a2b4b90e8cca56e7` | `4060ea81` |
| `utech_umcd-220_decoded_0x26400.bin` (decodificado) | 156 672 B (`0x26400`) | `982ef0290771a334159f834354220bc75e0ae66ca9236dbdee2146d7262f8cb3` | `c06cdadfb1f6db740afd2ffaa778aae2` | `70b4eaa8` |

El SHA-256 del volcado crudo coincide con el del archivo fuente recibido. No se disponía de un segundo volcado de referencia (`bios_check.bin`).

## Programación y uso

1. **Grabar en la flash únicamente** `firmware/utech_umcd-220_gd25q80_1MiB.bin`, empezando en la dirección `0x000000` de una GD25Q80 de 1 MiB. No recortar ni rellenar.
2. Antes de escribir, hacer copia de seguridad de la flash actual y, si es posible, **leer dos veces** y comparar SHA-256 para descartar errores de programador/contacto.
3. Después de programar, verificar la lectura de vuelta: debe dar SHA-256 `7c82a370b0a9c9eb9a0fb112b571a8eea3dbb5d6cbde07e95c3febfdc319b3a4`.
4. **No grabar** `utech_umcd-220_decoded_0x26400.bin`: es un artefacto de análisis de 156 672 bytes, no una imagen de arranque.

> Grabar una flash conlleva riesgo de dejar el equipo inservible. El veredicto es sobre la integridad del volcado, no una garantía de reparación.

## Esquema de decodificación

- `0x00000-0x0003F`: cabecera de 64 bytes **en claro** (no se transforma). Contiene el magic `0xABCD`, el byte `0xA5` en `0x06` y las cadenas `"04L-001"` (`0x18`) y `"001."` (`0x30`).
- `0x00040-0x263FF`: cuerpo codificado. Por cada bloque de 8 bytes `[A B]` (dos mitades de 4 bytes):
  - `decodificado[0:4] = B XOR 0xA5`
  - `decodificado[4:8] = A XOR 0xA5`
- `0x26400-0xFFFFF`: cola borrada (`0xFF`), que se omite en la imagen decodificada.

Ejemplo en `0x40`:

```text
crudo:     a5 a5 a5 a5 95 95 94 8b
decodif.:  30 30 31 2e 00 00 00 00   ->  "001.\0\0\0\0"
```

La imagen decodificada del repositorio conserva la cabecera `0x00-0x3F` en claro y decodifica únicamente `0x40-0x263FF`; por eso mide `0x26400` bytes y su SHA-256 es `982ef0290771a334159f834354220bc75e0ae66ca9236dbdee2146d7262f8cb3`. `tools/decode_sunplus.py` reproduce este archivo de forma determinista.

## Mapa de regiones

| Offset | Tamaño | Región | Evidencia principal |
| --- | --- | --- | --- |
| `0x00000-0x0003F` | 64 B | Cabecera en claro | Magic `0xABCD`; byte `0x06 = 0xA5`; `"04L-001"` en `0x18`; `"001."` en `0x30`; dword `0x9A249C96` en `0x20`. |
| `0x00040-0x0022F` | 496 B | Cadenas, metadatos y rutinas cortas | `"001."` en `0x40`; dword `0x9018E1BA` en `0x50`; `jr $ra` en `0x70` y `0xE8`; `"SUNPLUS"` en `0xA0`; `"reserved area"` en `0x110`; `jr $8` en `0x220`. |
| `0x00230-0x0173F` | 5 392 B | Código de arranque/inicialización MIPS32 | `jal 0x080000C0` en `0x230` (palabra `0x0E000030`); referencias a `0x88001930`, `0x88001940`, `0x8800199C`, `0x880019D8`; `0xBFC00200` en `0x464`; `0xBFFE8000` en `0x1144`; la rutina `0xA74-0xA90` devuelve `0x88001A0C`. |
| `0x01740-0x017FF` | 192 B | Tabla de saltos/datos auxiliares | `0x1740-0x17BF`: 32 palabras, de ellas 26 punteros RAM (`0x801AAD20` ×3, `0x801AE9AC` ×20, `0x801AF4D4` ×2, `0x801B4B30` ×1) y 6 literales empaquetados; `0x17C0-0x17FF`: literal corto, tabla de 16 bytes y relleno cero. |
| `0x01800-0x019FF` | 512 B | Tablas de datos | Punteros/constantes `0x88000AF0`, `0x801D718C`, etc.; secuencias estructuradas en `0x1940-0x19FF` (p. ej. `10 20 30 40 50 60 70 80 90 A0`, `04 05 06 07 08 0A 0C 0E 10 14 18 1C 20 28 30 38`). |
| `0x01A00-0x263FF` | 150 016 B (146.5 KiB) | Payload propietario de alta entropía | H = 7.9506 bits/byte; 256 valores de byte distintos; cabecera `0x1A10 = 0x00000000`, `0x1A14 = 0x00024190`, `0x1A18 = 0x000243DD`; sin firma estándar de compresión identificada. |
| `0x026400-0xFFFFF` | 891 904 B (871 KiB) | Cola borrada | 100 % `0xFF`; último byte no-`FF` en `0x263FF`; 217 de 256 bloques de 4 KiB son todo `FF`; ningún bloque todo `00`. |

## Evidencia de integridad

- **Tamaño exacto:** 1 048 576 bytes = 1 MiB (`0x100000`), sin bytes faltantes ni sobrantes.
- **Distribución de bytes (crudo):** `0xFF` = 892 427 (85.1085 %); `0x00` = 441 (0.0421 %); 256 valores distintos; entropía global 1.7853 bits/byte.
- **Región programada:** `0x00000-0x263FF` = 156 672 bytes; entropía 7.9175 bits/byte. Último byte no-`FF`: `0x263FF`.
- **Cola:** `0x26400-0xFFFFF` = 891 904 bytes, 100 % `0xFF`; los últimos 64 KiB (`0xF0000-0xFFFFF`) también son 100 % `0xFF`.
- **Bloques de 4 KiB:** 256 en total; 40 únicos; 39 bloques no-`FF` únicos; 217 bloques todo `FF`; 0 bloques todo `00`. Bloque 38 (`0x26000`) parcial: H = 2.7518, 3 078 bytes `FF`, 7 bytes `00`.
- **Entropía por 64 KiB:** `0x00000` = 7.8983; `0x10000` = 7.8667; `0x20000` = 4.0383; `0x30000-0xFFFFF` (13 bloques) = 0.0000, todo `FF`.
- **Boot + tablas (`0x40-0x19FF`, decodificado):** 6 592 bytes, H = 5.1516, 228 valores distintos; código MIPS32, cadenas y tablas coherentes. Bloques de 4 KiB del payload (`0x2000-0x25FFF`): H entre 7.7700 (`0x11000`) y 7.9315 (`0x9000`), sin huecos de relleno.
- **Payload (`0x1A00-0x263FF`):** 150 016 bytes, H = 7.9506, los 256 valores de byte presentes (conteos decodificados: `00` = 1 214, `FF` = 1 048; en crudo: `00` = 391, `FF` = 509).
- **Sin señales de lectura defectuosa:** no hay bloques todo `00`, ni patrones alternantes `FF/00`, ni huecos aleatorios; la decodificación produce código coherente y la cola termina en una frontera limpia.
- **Pruebas negativas:** no se encontraron firmas estándar de compresión/archivo con estructura válida; zlib/gzip/bzip2/lzma no descomprimen el payload; CRC32, Adler-32 y suma de 32 bits no reproducen el candidato de checksum `0x9A249C96` ni los demás candidatos probados. Detalles en `docs/ANALISIS_TECNICO.md`.

## Verificación reproducible

Requiere Python 3 (solo biblioteca estándar). Desde la raíz del repositorio:

```bash
sha256sum -c analysis/sha256sums.txt

python3 tools/verify_dump.py

python3 tools/decode_sunplus.py \
  firmware/utech_umcd-220_gd25q80_1MiB.bin \
  decoded_test.bin --force
sha256sum decoded_test.bin
# Esperado: 982ef0290771a334159f834354220bc75e0ae66ca9236dbdee2146d7262f8cb3  decoded_test.bin
rm decoded_test.bin

python3 tools/entropy_map.py \
  firmware/utech_umcd-220_gd25q80_1MiB.bin analysis
```

`tools/verify_dump.py` comprueba tamaño, SHA-256, preservación de cabecera, decodificación reproducible, cola `0xFF`, último byte no-`FF`, bloques de 4 KiB y resumen de entropía. La salida esperada termina con `RESULTADO: verificacion completa correcta.`

## Alcance, limitaciones y notas legales

- **Sin segundo volcado:** no había un `bios_check.bin` ni otro volcado del mismo modelo para comparar. El veredicto A se basa en integridad estructural y coherencia interna.
- **Payload no validado:** el bloque `0x1A00-0x263FF` parece un contenedor/compresión propietaria de Sunplus. La ausencia de firmas estándar no implica corrupción, pero tampoco puede demostrarse su integridad interna sin un volcado conocido bueno, un checksum documentado o documentación del SoC.
- **NVRAM/configuración:** este chip no contiene una región de configuración; si el equipo guarda ajustes, están en otro dispositivo (otra memoria, EEPROM, MCU) o nunca se programaron aquí.
- **Derechos:** los binarios de firmware son propiedad de sus respectivos titulares. La licencia MIT de `LICENSE` aplica solo a los scripts, la documentación y el análisis originales. Véase `NOTICE.md`.

## English summary

Public dump of the **1 MiB SPI NOR flash (GigaDevice GD25Q80)** from a **UTECH UMCD-220** CD/audio system. The image has a 64-byte plaintext header (magic `0xABCD`, key byte `0xA5` at `0x06`) followed by an encoded region `0x40-0x263FF` (per 8-byte block: XOR `0xA5` and swap the two 4-byte halves). Decoding yields coherent little-endian Sunplus MIPS32 boot code, tables and strings (`"SUNPLUS"`, `"reserved area"`, `"04L-001"`), plus a 150,016-byte high-entropy proprietary payload at `0x1A00-0x263FF`. The tail `0x26400-0xFFFFF` is erased `0xFF`. **Verdict: A — the dump is complete and structurally intact**; there is no NVRAM/config region in this flash and no sign of a bad SPI read. Caveat: the proprietary payload could not be decompressed or checksum-verified without a known-good dump or Sunplus documentation. Program only the raw file into a GD25Q80; the decoded file is for analysis only.

---

Mantenido por [Danielk10](https://github.com/Danielk10). Repositorio: <https://github.com/Danielk10/utech-umcd-220-firmware>.
