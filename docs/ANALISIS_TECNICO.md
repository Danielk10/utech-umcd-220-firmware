# Análisis técnico — UTECH UMCD-220, flash GD25Q80 (1 MiB)

## 1. Objetivo y alcance

Este informe documenta el análisis del volcado SPI de 1 MiB de un sistema de audio con CD **UTECH UMCD-220**, recibido como `firmware_radio.bin` (también llamado `bios.bin`), y responde a la pregunta de diagnóstico:

- **A)** firmware íntegro;
- **B)** corrupción de NVRAM/configuración;
- **C)** corrupción del bootloader o del código principal;
- **D)** lectura defectuosa del programador SPI.

El volcado se analizó sin modificar el archivo fuente. Se trabajó sobre copias verificadas por SHA-256. No se disponía de un segundo volcado de referencia (`bios_check.bin`) ni de documentación pública de Sunplus sobre el formato del payload.

La evidencia completa y reproducible está en `firmware/`, `analysis/` y `tools/`. Este documento resume la metodología, los offsets clave y el veredicto.

## 2. Muestra y hashes

| Archivo | Tamaño | SHA-256 | MD5 | CRC32 |
| --- | --- | --- | --- | --- |
| Volcado crudo original (`utech_umcd-220_gd25q80_1MiB.bin`) | 1 048 576 B (`0x100000`) | `7c82a370b0a9c9eb9a0fb112b571a8eea3dbb5d6cbde07e95c3febfdc319b3a4` | `751d2302731e0694a2b4b90e8cca56e7` | `4060ea81` |
| Imagen decodificada (`utech_umcd-220_decoded_0x26400.bin`) | 156 672 B (`0x26400`) | `982ef0290771a334159f834354220bc75e0ae66ca9236dbdee2146d7262f8cb3` | `c06cdadfb1f6db740afd2ffaa778aae2` | `70b4eaa8` |

Notas:

- El SHA-256 del volcado crudo coincide con el del archivo fuente recibido.
- La imagen decodificada **no es un segundo volcado**: es un artefacto derivado del volcado crudo. Conserva la cabecera `0x00-0x3F` en claro y contiene el cuerpo decodificado `0x40-0x263FF`; la cola `0xFF` se omite.
- `analysis/sha256sums.txt` contiene los SHA-256 de ambos binarios.

## 3. Cabecera en claro: `0x00000-0x0003F`

La cabecera de 64 bytes no está codificada; es legible directamente en el volcado crudo:

```text
0000    cd ab 00 00 0a 00 a5 00 00 00 00 10 70 00 00 a8  |............p...|
0010    00 00 00 00 00 00 00 00 30 34 4c 2d 30 30 31 00  |........04L-001.|
0020    96 9c 24 9a 00 00 00 00 00 00 00 00 00 00 00 00  |..$.............|
0030    30 30 31 2e 00 00 00 00 00 00 00 00 00 00 00 00  |001.............|
```

Palabras de 32 bits en little-endian:

| Offset | Bytes | Dword LE | Observación |
| --- | --- | --- | --- |
| `0x00` | `cd ab 00 00` | `0x0000ABCD` | Magic/identificador de formato. |
| `0x04` | `0a 00 a5 00` | `0x00A5000A` | El byte `0x06` es `0xA5`, la clave usada por el cuerpo. |
| `0x08` | `00 00 00 10` | `0x10000000` | Constante; no interpretada (¿tamaño/atributo?). |
| `0x0C` | `70 00 00 a8` | `0xA8000070` | Alias KSEG1 de la flash (`0xA8000000`) + offset `0x70`; en `0x70` hay `jr $ra`. |
| `0x18` | `30 34 4c 2d 30 30 31 00` | — | Cadena ASCII `"04L-001\0"`. |
| `0x20` | `96 9c 24 9a` | `0x9A249C96` | Candidato a checksum/firma; no coincide con CRC32/Adler-32/suma32 (véase §10). |
| `0x30` | `30 30 31 2e 00 00 00 00` | `0x2E313030` | Cadena `"001."`; reaparece decodificada en `0x40`. |
| Resto | — | `0` | Relleno cero. |

El byte `0xA5` en `0x06` coincide con la clave que decodifica correctamente el cuerpo. La hipótesis de formato es consistente: cabecera de 64 bytes en claro + cuerpo ofuscado mediante XOR con esa clave e intercambio de mitades.

## 4. Transformación y decodificación

Regla observada:

- `0x00000-0x0003F`: sin transformar.
- `0x00040-0x263FF`: para cada bloque de 8 bytes, con dos mitades de 4 bytes `A = raw[i:i+4]` y `B = raw[i+4:i+8]`:

```text
decoded[i:i+4]     = B XOR 0xA5
decoded[i+4:i+8]   = A XOR 0xA5
```

- `0x26400-0xFFFFF`: cola borrada (`0xFF`), no incluida en la imagen decodificada.

Ejemplos verificados:

| Offset | Crudo | Decodificado | Interpretación |
| --- | --- | --- | --- |
| `0x40` | `a5 a5 a5 a5 95 95 94 8b` | `30 30 31 2e 00 00 00 00` | ASCII `"001.\0\0\0\0"`. |
| `0x50` | `a5 a5 a5 a5 1f 44 bd 35` | `ba e1 18 90 00 00 00 00` | Dword `0x9018E1BA` + ceros. |
| `0x70` | (decodificado) | `08 00 e0 03 00 00 00 00` | `0x03E00008` = `jr $ra`; `nop` en delay slot. |

La transformación es una biyección (XOR byte a byte + permutación de bytes dentro de cada bloque de 8), por lo que **no cambia la entropía**; sí cambia el histograma de valores `0x00`/`0xFF`. El intercambio de mitades es imprescindible: aplicar solo XOR `0xA5` no produce código MIPS coherente.

La imagen decodificada del repositorio conserva la cabecera original `0x00-0x3F` y decodifica `0x40-0x263FF`. `tools/decode_sunplus.py` reproduce exactamente el archivo y su SHA-256.

**Nota para leer el desensamblado:** el rango `0x40-0x22F` mezcla cadenas, metadatos y rutinas cortas; por eso `llvm-objdump` muestra instrucciones sin sentido en `0x40` (allí está el texto `"001."`). El código principal de arranque/inicialización comienza en `0x230` (`jal 0x080000C0`). El rango `0x1740-0x19FF` contiene tablas de datos; su desensamblado es ruido. En `0x70` y `0xE8` sí hay rutinas cortas reales que terminan en `jr $ra`.

## 5. Arquitectura y mapa de memoria

El software decodificado es **MIPS32 little-endian** coherente:

- instrucciones con delay slots (`jal`, `jr $ra`, `beq`/`bne`, `nop` en el slot);
- instrucciones de coprocesador 0 (`mtc0`/`mfc0`) en `0xC0-0x100`;
- accesos a registros MMIO y llamadas a funciones en RAM;
- cadenas `"SUNPLUS"` (`0xA0`) y `"reserved area"` (`0x110`).

Mapa deducido:

| Dirección / rango | Uso | Evidencia en el volcado |
| --- | --- | --- |
| `0x08000000` | Base física / dirección de enlace de la flash (offset 0 = inicio de imagen) | Campos de destino `JAL` con prefijo `0x08000000`: en `0x230`, palabra `0x0E000030` → destino `0x080000C0` (offset `0xC0`). |
| `0x88000000` | Alias KSEG0 de la flash (cacheable) | `lui $2,0x8800` + `addiu` a `0x1930`, `0x1940`, `0x199C`, `0x19D8`, `0x1A00`; referencias `0x880016EC`, `0x880016F0`, `0x88001A0C`. |
| `0xA8000000` | Alias KSEG1 de la flash (uncached) | Dword de cabecera en `0x0C` = `0xA8000070`; offset `0x70` contiene `jr $ra`. |
| `0x80000000` | Base de RAM MIPS | `lui $2,0x8000` + `addiu 0x25E4` → `0x800025E4`; tabla `0x1740` con destinos `0x801Axxxx`; llamadas a `0x801Bxxxx`/`0x801Exxxx`. |
| `0x801A0000` en adelante | Zona de carga/ejecución en RAM (inferida) | La tabla `0x1740-0x17BF` contiene destinos `0x801AAD20`, `0x801AE9AC`, `0x801AF4D4`, `0x801B4B30`; el código llama a funciones como `0x801BCC88`, `0x801BD9F0`, `0x801BA6F8`, `0x801BFB68`, `0x801E4270`. |
| `0xBFFE8000` | Bloque MMIO / registros de periféricos | `lui $26,0xBFFE` + `ori $26,$26,0x8000` en `0x1144`/`0x1148` (también en `0x2A4`, `0x600`, `0x1230`, `0x1290`, `0x1324`, `0x1538`, `0x1614`, `0x1630`); `lw 0x108($26)` en `0x114C`. |
| `0xBFC00200` | Referencia de arranque/registro | `lui $8,0xBFC0` (`0x464`) + `ori $8,$8,0x0200` (`0x468`) → `0xBFC00200`; `lw $9,0($8)` en `0x46C`. |

Aclaraciones:

- El **modelo exacto del SoC Sunplus no está identificado** en el volcado; solo la arquitectura MIPS32 little-endian y el vendor `"SUNPLUS"`.
- La dirección física/base `0x08000000` y los alias KSEG0/KSEG1 son coherentes con el mapa estándar de MIPS32 y con las instrucciones observadas. Un `JAL` mostrado por `llvm-objdump` como `0x80000c0` corresponde a `0x080000C0`; si el código se ejecuta desde el alias KSEG0, el mismo destino es `0x880000C0` (mismo offset `0xC0` de la flash).
- La zona de ejecución en RAM `0x801A0000+` es una inferencia a partir de los destinos de la tabla y de las llamadas; el tamaño de RAM no se conoce.
- En `analysis/disassembly_0x0040-0x19FF.txt`, las anotaciones de `llvm-objdump` del tipo `<..._size+0x7ffe....>` para direcciones `0x801xxxxx` son artefactos del ELF contenedor (que solo cubre `0x26400` bytes), no direcciones del firmware.

## 6. Cadenas, código de arranque y tablas

### 6.1 Cadenas relevantes

En la cabecera cruda:

- `0x0018`: `04L-001`
- `0x0030`: `001.`

En la imagen decodificada (`0x40-0x1A00`):

- `0x0040`: `001.`
- `0x00A0`: `SUNPLUS`
- `0x0110`: `reserved area`

Otras cadenas imprimibles de ese rango (`0x17A0`, `0x17B8`, `0x17D0`, etc.) son **tablas empaquetadas** de bytes/valores (por ejemplo `Y[cbaZHIKSRQJ<=?`), no mensajes de texto. En el volcado crudo aparecen secuencias como `ZZZZ...` en `0x00B0` y `0x0200`: son relleno `0xFF` del área decodificada transformado por XOR (`0xFF XOR 0xA5 = 0x5A = 'Z'`), no texto real. El payload contiene únicamente cadenas aleatorias sin significado.

### 6.2 Evidencia de código MIPS32 coherente

| Offset | Palabra / bytes | Interpretación |
| --- | --- | --- |
| `0x0070` | `0x03E00008` | `jr $ra` (retorno de rutina corta). |
| `0x00E8` | `0x03E00008` | `jr $ra` (otra rutina corta). |
| `0x0220` | `0x01000008` | `jr $8`. |
| `0x0230` | `0x0E000030` | `jal 0x080000C0` (llamada a rutina en offset `0xC0`). |
| `0x0464-0x046C` | `lui $8,0xBFC0`; `ori $8,$8,0x0200`; `lw $9,0($8)` | Referencia a `0xBFC00200`. |
| `0x0690`, `0x07A4` | `lui $2,0x8800` + `addiu 0x1930` / `0x1940` | Punteros a tablas en flash `0x88001930` y `0x88001940`. |
| `0x0A50-0x0A70` | `lw $2,0x130($22)` ... `sll $4,$4,2` ... `lw $4,0($4)` ... `andi $4,$4,0xffff` | Rutina que indexa una tabla con `$4` y deja un valor de 16 bits en `$4`. |
| `0x0A74-0x0A90` | `lui $2,0x8800`; `addiu $2,$2,0x1A00`; `jr $ra`; `addiu $2,$2,0x0C` (delay slot) | Devuelve `0x88001A0C` (puntero al payload `0x1A00` + `0xC`). |
| `0x0F04`, `0x0F14` | `lui $2,0x8800` + `addiu 0x199C`; `lui $3,0x8800` + `addiu 0x19D8` | Punteros a tablas `0x8800199C` y `0x880019D8`. |
| `0x1144-0x114C` | `lui $26,0xBFFE`; `ori $26,$26,0x8000`; `lw $27,0x108($26)` | Acceso MMIO a `0xBFFE8000 + 0x108`. |

### 6.3 Tabla `0x1740-0x17BF`

La región `0x1740-0x17BF` contiene 32 palabras de 32 bits:

- 26 entradas son punteros a RAM:
  - `0x801AAD20` (3 veces),
  - `0x801AE9AC` (20 veces),
  - `0x801AF4D4` (2 veces),
  - `0x801B4B30` (1 vez).
- 6 entradas son literales empaquetados en ASCII (offsets `0x17A0`, `0x17A4`, `0x17A8`, `0x17AC`, `0x17B8`, `0x17BC`).

La zona `0x17C0-0x17FF` contiene un literal corto (`0x00001A21` en `0x17C0`), ceros y una tabla de 16 bytes en `0x17D0` (`43 42 41 3e 28 29 2b 33 32 31 2a 18 19 1b 23 22`).

### 6.4 Tablas de datos `0x1800-0x19FF`

Contienen punteros, constantes y secuencias claramente estructuradas, no ruido:

- `0x1800`: repeticiones de `0x88000AF0` (puntero a flash).
- `0x1820-0x183C`: punteros a RAM (`0x801D718C`, `0x801D781C`, `0x801BF520`, `0x801D6EFC`, `0x801D7294`) y a flash (`0x88000AF8`, `0x88000AF0`).
- `0x1848`: `0x801BD810`; `0x184C`: `0x00010000`; `0x1850`: `0x88000B00`.
- `0x1864-0x186F`: `55 55 aa aa 00 08 74 01 ff ff ff ff`.
- `0x1940-0x1949`: `10 20 30 40 50 60 70 80 90 a0`.
- `0x1960-0x1968`: `40 50 60 70 80 a0 c0 e0 ff`.
- `0x1970-0x197F`: `04 05 06 07 08 0a 0c 0e 10 14 18 1c 20 28 30 38`.
- `0x19F0-0x19FF`: `03 03 04 04 05 05 06 06 07 07 08 08 09 09 0a 0a`.

La presencia de estas tablas, junto con el código y las cadenas, confirma que `0x40-0x19FF` se decodifica correctamente y tiene estructura de firmware, no de datos corruptos.

## 7. Payload de alta entropía: `0x1A00-0x263FF`

### 7.1 Estadísticas

| Métrica | Valor |
| --- | --- |
| Longitud | 150 016 bytes (`0x24A00`, 146.5 KiB) |
| Entropía (crudo y decodificado) | 7.9506 bits/byte |
| Valores de byte distintos | 256 (todos) |
| Conteos en crudo | `0x00` = 391; `0xFF` = 509 |
| Conteos en decodificado | `0x00` = 1 214; `0xFF` = 1 048 |
| Subregión `0x1A00-0xDFFF` (dec) | 50 688 B, H = 7.9659; `00` = 61, `FF` = 363 |
| Subregión `0xE000-0x263FF` (dec) | 99 328 B, H = 7.8850; `00` = 1 153, `FF` = 685 |

La entropía es uniforme y alta en todo el bloque; no hay sectores borrados ni huecos de relleno dentro del payload. En ventanas de 512 B, los valores más bajos están en la cabecera del payload (`0x1A00-0x1BFF`, H = 7.1341) y en torno a `0xE600-0xE7FF` (H ≈ 7.25), sin llegar a niveles propios de relleno. Esto es compatible con un contenedor comprimido/cifrado propietario o con una mezcla de datos y tablas internas.

### 7.2 Cabecera del payload

Primeras ocho palabras de 32 bits en `0x1A00` (decodificado):

| Offset | Dword LE |
| --- | --- |
| `0x1A00` | `0x81818B81` |
| `0x1A04` | `0xE91CC4E1` |
| `0x1A08` | `0x99050A86` |
| `0x1A0C` | `0xA4B31B86` |
| `0x1A10` | `0x00000000` |
| `0x1A14` | `0x00024190` |
| `0x1A18` | `0x000243DD` |
| `0x1A1C` | `0xBA5B337A` |

Indicios estructurales:

- La rutina de arranque `0xA74-0xA90` construye `0x88001A00` y retorna `0x88001A0C`, dentro de esta cabecera.
- `0x1A10 = 0` y muy especialmente `0x1A14 = 0x24190` y `0x1A18 = 0x243DD` son valores poco probables por azar en 32 bits. Ambos caen dentro del rango del payload (`0x1A00-0x263FF`), tanto si se interpretan como offsets absolutos de archivo como si son relativos al inicio del payload (`0x24190 - 0x1A00 = 0x22790`; `0x243DD - 0x1A00 = 0x229DD`).
- Esto sugiere un contenedor con cabecera y tablas/punteros internos, probablemente cargado/descomprimido por el bootloader a RAM `0x801A0000+`. El formato exacto no está identificado.

### 7.3 Pruebas de firmas y descompresión

Se buscaron firmas estándar en el volcado crudo, en la imagen decodificada y en el payload: ELF, SPHE, MTK, JieLi, PNG, JPEG, ZIP, GZIP, XZ, BZIP2, ZSTD, LZ4, SquashFS, cramfs, JFFS2, uImage, LZMA-alone, entre otras. Resultado:

- **No se encontró ninguna firma estándar con estructura válida.**
- La magia de 2 bytes `0x1985` (JFFS2, little-endian) aparece 3 veces en el payload crudo y 5 veces en el decodificado, pero son apariciones aisladas sin cabeceras de nodo/bloques JFFS2 reconocibles; su frecuencia es compatible con azar en 150 KB y no se consideran evidencia de JFFS2.

Intentos de descompresión (todos fallidos, sin salida válida):

- `zlib` con `wbits` 15, -15 (raw deflate), 31 (gzip) y 47 (auto) en offsets `0x0`, `0xC`, `0x10`, `0x14`, `0x18`, `0x1C`, `0x20` y `0x100` del payload crudo y decodificado, y en los mismos offsets sobre el área completa de datos `0x0-0x263FF`.
- `bz2`, `gzip`, `lzma` (formatos XZ/ALONE/auto y filtros raw LZMA1/LZMA2) en el payload a partir de esos offsets.
- Barrido de todos los pares de bytes compatibles con cabecera zlib en el payload (154 candidatos en decodificado, 137 en crudo): ninguno descomprime.
- `tools/decode_sunplus.py` solo aplica la transformación XOR+intercambio; no hay un algoritmo de descompresión estándar que produzca un resultado coherente.

Conclusión: el payload no usa un formato estándar reconocible por estas herramientas. Esto es esperable en un firmware Sunplus propietario y **no demuestra por sí mismo corrupción**, pero impide verificar su integridad interna.

## 8. NVRAM / configuración

- Los últimos 64 KiB (`0xF0000-0xFFFFF`) son **100 % `0xFF`** (65 536 bytes, entropía 0, un solo valor de byte).
- De hecho, toda la cola `0x26400-0xFFFFF` (891 904 bytes) es 100 % `0xFF`; el último byte no-`FF` del volcado está en `0x263FF`.
- No hay estructuras, cadenas, tablas ni bloques con datos en esa zona.

Por tanto, **en esta flash no existe una región de NVRAM/configuración**: la opción **B queda descartada para este chip**. Si el equipo almacena ajustes, deben estar en otro dispositivo (otra memoria, EEPROM, MCU) o fuera del alcance de este volcado.

## 9. Señales de lectura defectuosa (bad SPI read)

Se comprobaron los indicadores habituales de una lectura defectuosa:

| Indicador | Resultado |
| --- | --- |
| Tamaño del volcado | Exacto: 1 048 576 bytes = 1 MiB (`0x100000`). |
| Cola borrada | `0x26400-0xFFFFF`: 891 904 bytes, todos `0xFF`; ningún dato residual después de `0x263FF`. |
| Frontera de fin de datos | Limpia y alineada: último no-`FF` en `0x263FF`, inicio de cola en `0x26400`. |
| Bloques de 4 KiB | 256 bloques; 217 todo `FF`; 0 todo `00`; 39 bloques no-`FF` únicos; 40 únicos en total (los 39 no-`FF` + el bloque `FF`). |
| Patrones de error típicos | No hay bloques todo `00`, ni alternancia `FF/00`, ni zonas con datos de relleno intercalados dentro del payload. |
| Coherencia tras decodificar | Cabecera legible, cadenas reales, código MIPS32 con delay slots coherentes, tablas estructuradas y referencias de dirección consistentes. |
| Payload | Entropía uniforme, todos los valores de byte presentes, sin caídas a relleno dentro de `0x1A00-0x263FF`. |

La opción **D (lectura defectuosa del programador) no está soportada** por la evidencia. Limitación: se trata de un único volcado; para archivo y reparación se recomienda leer la flash dos veces y comparar SHA-256, y verificar contactos/adaptador si aparece cualquier diferencia.

Estadísticas de apoyo:

- Todo el crudo: `0xFF` = 892 427 (85.1085 %), `0x00` = 441 (0.0421 %), 256 valores distintos, H = 1.7853 bits/byte.
- Área con datos `0x00000-0x263FF`: 156 672 bytes, H = 7.9175.
- Boot + tablas decodificados `0x40-0x19FF`: 6 592 bytes, H = 5.1516, 228 valores distintos; `00` = 2 382, `FF` = 192.
- Bloques de 4 KiB del payload (`0x2000-0x25FFF`): H entre 7.7700 (`0x11000`) y 7.9315 (`0x9000`); bloque 0 = 5.1323; bloque 1 = 6.3879; bloque 2 = 7.9167; bloque 38 (`0x26000`) parcial = 2.7518 (3 078 `FF`, 7 `00`).

Entropía por bloques de 64 KiB (crudo):

| Offset | Tamaño | `0x00` | `0xFF` | Bytes únicos | Bloques 4 KiB únicos | Entropía (bits/byte) |
| --- | --- | --- | --- | --- | --- | --- |
| `0x00000` | 65 536 | 246 | 202 | 256 | 16 | 7.8983 |
| `0x10000` | 65 536 | 141 | 218 | 256 | 16 | 7.8667 |
| `0x20000` | 65 536 | 54 | 40 039 | 256 | 8 | 4.0383 |
| `0x30000-0xFFFFF` | 13 × 65 536 | 0 | 851 968 | 1 | 1 (todas iguales) | 0.0000 |

Los datos completos por bloque están en `analysis/entropy_4k.csv` y `analysis/entropy_64k.csv`.

## 10. Checksums

Candidatos probados: `0x9A249C96` (dword en `0x20`), su versión byte-swapped `0x969C249A`, y los valores `0xA8000070`, `0x10000000`, `0x00A5000A`, `0x9018E1BA`, `0x00024190`, `0x000243DD`.

Algoritmos: CRC32 (IEEE, `zlib.crc32`), Adler-32 (`zlib.adler32`) y suma de 32 bits, sobre las regiones crudas y decodificadas (todo el volcado, área de datos, cabecera, boot y payload). **Ninguno coincidió.**

Valores CRC32 de referencia:

| Región | CRC32 |
| --- | --- |
| Todo el crudo (`0x00000-0xFFFFF`) | `4060ea81` |
| Área de datos cruda (`0x00000-0x263FF`) | `6f9a2448` |
| Cabecera cruda (`0x00000-0x0003F`) | `7688610b` |
| Boot/tablas crudos (`0x00040-0x019FF`) | `737bc6c8` |
| Payload crudo (`0x01A00-0x263FF`) | `2e764691` |
| Área decodificada (`0x00000-0x263FF`) | `70b4eaa8` |
| Boot/tablas decodificados (`0x00040-0x019FF`) | `f44b6c46` |
| Payload decodificado (`0x01A00-0x263FF`) | `8a1bd5f8` |

El dword `0x9A249C96` de la cabecera sigue siendo un **candidato a checksum/firma no verificado**; podría usar un algoritmo propietario, cubrir solo parte de los datos o incluir una semilla/clave.

## 11. Veredicto A / B / C / D

| Opción | Veredicto | Razonamiento |
| --- | --- | --- |
| **A — firmware íntegro** | **Soportado (mejor explicación), con salvedad** | El volcado tiene tamaño completo, cabecera en claro coherente, cuerpo que decodifica a código MIPS32 y tablas estructuradas, cola `0xFF` limpia que empieza justo tras el último byte de datos (`0x263FF`/`0x26400`), y ausencia de patrones de lectura defectuosa. La integridad estructural está demostrada; la integridad interna del payload propietario no puede verificarse sin referencia. |
| **B — NVRAM/configuración corrupta** | **Descartado para este chip** | Toda la cola `0x26400-0xFFFFF` (y los últimos 64 KiB) es 100 % `0xFF`; no hay región de configuración/NVRAM en este volcado. |
| **C — bootloader/código principal corrupto** | **No soportado para el bootloader; salvedad en el payload** | El código de arranque y las tablas en `0x40-0x19FF` son coherentes y completos; no hay signos de corrupción. El payload `0x1A00-0x263FF` no se puede validar internamente, por lo que no se puede descartar al 100 % una corrupción localizada no detectable por entropía/estructura, aunque no hay evidencia de ella. |
| **D — mala lectura SPI** | **No soportado** | Tamaño exacto, frontera de cola limpia, cero bloques `00`, bloques no-`FF` únicos, entropía uniforme en el payload y decodificación coherente. Un solo volcado es la única limitación; se recomienda releer y comparar. |

**Conclusión:** la evidencia respalda **A**: el volcado es un firmware completo y estructuralmente íntegro del UTECH UMCD-220. Si el equipo muestra una pantalla azul congelada al arrancar, este análisis sugiere mirar primero hardware/contacto de la flash y otros componentes, o un fallo interno del payload propietario que requeriría un volcado conocido bueno o documentación Sunplus para confirmarse. No hay indicios de NVRAM corrupta ni de lectura defectuosa en esta imagen.

## 12. Limitaciones y próximos pasos

Limitaciones:

- No hay segundo volcado (`bios_check.bin`) del mismo modelo para comparar.
- No hay documentación pública del formato de payload Sunplus ni del checksum de cabecera.
- El modelo exacto del SoC y el tamaño de RAM no están identificados.
- El análisis se basa en un único volcado; no se ha probado el firmware en hardware real.

Próximos pasos recomendados:

1. Leer la flash dos veces con el programador y comparar SHA-256; si difieren, revisar contacto/adaptador/alimentación.
2. Comparar con un volcado conocido bueno de otro UMCD-220 si aparece; los primeros puntos a comparar son `0x00-0x40`, `0x230-0x19FF` y la frontera `0x263FF/0x26400`.
3. Si el equipo se reprograma con la imagen cruda y sigue igual, revisar soldadura/contactos de la GD25Q80, alimentación, cristal, reset, RAM/SoC y el resto de la placa.
4. Si se consigue documentación de servicio de Sunplus o un dump de otro equipo, validar el checksum de `0x20` y el formato del payload `0x1A00-0x263FF`.
5. No programar `utech_umcd-220_decoded_0x26400.bin` en la flash; solo la imagen cruda de 1 MiB.

## 13. Reproducibilidad

Desde la raíz del repositorio:

```bash
sha256sum -c analysis/sha256sums.txt
python3 tools/verify_dump.py
python3 tools/decode_sunplus.py \
  firmware/utech_umcd-220_gd25q80_1MiB.bin decoded_test.bin --force
sha256sum decoded_test.bin
rm decoded_test.bin
python3 tools/entropy_map.py \
  firmware/utech_umcd-220_gd25q80_1MiB.bin analysis
```

Los scripts usan solo la biblioteca estándar de Python 3. El desensamblado se generó con `llvm-objdump` (target `mipsel`) y se incluye como artefacto de texto en `analysis/`.

## 14. Licencia y derechos

Los scripts, la documentación y los análisis originales están bajo licencia MIT (`LICENSE`). Los binarios de firmware **no** están cubiertos por esa licencia y permanecen sujetos a los derechos de sus titulares; véase `NOTICE.md`.
