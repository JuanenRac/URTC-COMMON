<!-- =============================================================================
URTC-COMMON
Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/URTC_COMMON_BANNER.svg" alt="URTC-COMMON banner" width="100%">
</p>

# 🧩 URTC-COMMON

<p align="center"><a href="README.md">🇺🇸 English</a> | 🇪🇸 <b>Español</b> | <a href="README_fra.md">🇫🇷 Français</a> | <a href="README_ita.md">🇮🇹 Italiano</a> | <a href="README_deu.md">🇩🇪 Deutsch</a> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | <a href="README_por.md">🇵🇹 Português</a></p>

### El protocolo CAN como datos: especificación, códecs generados, vectores de conformidad y transportes compartidos

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Format-JSON%20%2B%20Python-083fa1.svg" alt="Format">
  <img src="https://img.shields.io/badge/Languages-8-00E5FF.svg" alt="Languages">
  <img src="https://img.shields.io/badge/Version-0.4.0-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Tests-3913-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Maturity-functional-0F6CBD.svg" alt="Maturity">
</p>

---

**Aviso de honestidad: qué funciona hoy de verdad:** este repositorio contiene una especificación, generadores, vectores de prueba y una pequeña biblioteca Python. Todo se ejecuta y se prueba en CI, y URTC, URTC-FLASHER, URTC-TESTER, URTC-UPDATER, URTC-WEB-STUDIO, URTC-GATEWAY, URTC-SMART-RACK y URTC-VISION-TOOL llevan copias de partes de él, vigiladas por un archivo de bloqueo; lo que un repositorio no toma de aquí lo sigue escribiendo a mano. Las pruebas que comparan la especificación con esas copias leen su texto cuando los repositorios están clonados junto a este, y se omiten cuando no lo están. Nada de esto se ha ejecutado contra una placa ni un adaptador CAN: los transportes se prueban con simulaciones, y la especificación indica para cada identificador qué implementaciones lo definen, de modo que las lagunas se ven en lugar de darse por resueltas.

---

> **Estado de seguridad física y de ciberseguridad:** este ecosistema no es un sistema de seguridad certificado y la placa del cabezal solo se ha probado en banco, no en uso diario. El bootloader principal comprueba las imágenes de firmware con CRC32 y un registro Ed25519 frente a una tabla de claves públicas, y no guarda ningún secreto; las versiones oficiales se firman con la clave de firma de imágenes de la versión, mientras que las compilaciones de banco confían en una clave pública de desarrollo (`signing_key_kind: dev`), así que cualquiera puede producir una imagen que un bootloader de banco acepte; la parada por CAN, varios cabezales en un bus y el soporte de herramientas no se han probado en placas. Lee la [línea base de seguridad](https://github.com/JuanenRac/URTC-DOCS/blob/main/docs/SECURITY_BASELINE.md) y el [modelo de amenazas](https://github.com/JuanenRac/URTC-DOCS/blob/main/docs/THREAT_MODEL.md) antes de fiarte de cualquier afirmación de este repositorio sobre la seguridad de una persona.

## 📋 De un vistazo

| | |
|---|---|
| Versión | `0.4.0` |
| Madurez | Funcional |
| Tests | 3913 |
| Tecnología | JSON / Python |
| En hardware real | Solo simulado: probado con emuladores, dobles de prueba o simuladores; no consta ninguna ejecución en hardware real para esta versión |

**Ir a:** [Resumen](#-resumen) · [Arquitectura](#-arquitectura) · [Inicio rápido](#-inicio-rápido) · [Pruebas](#-pruebas) · [Estructura](#-estructura-del-repositorio) · [Relacionados](#-proyectos-relacionados)

<!-- urtc-section:status_common -->
## 🚦 Estado del proyecto

🟢 hecho y verificado · 🟡 funciona, con límites conocidos · 🟠 a medias o sin verificar · 🔴 sin hacer o sin funcionar. Nada es verde si nunca corrió en hardware real.

| Parte | Estado | Lo que el repositorio puede demostrar |
| --- | :---: | --- |
| Software | 🟡 | Código compartido que usan los demás programas; comprobado solo con pruebas en un PC. |
| Pruebas | 🟢 | La batería de pruebas pasa en la CI en cada subida. |
| Seguridad | 🟡 | Las versiones se firman con Ed25519 y se comprueban antes de usarlas; el manejo de las claves no lo ha revisado nadie más. |
| Interfaz y protocolos | 🟡 | Las rutas o los mensajes que ofrece están documentados y probados con un cliente; aún no los han usado todos los clientes |
| Despliegue | 🟠 | Publicado como release; instalarlo en un equipo limpio está documentado pero no consta |
| Documentación | 🟡 | README en ocho idiomas y documentos de referencia; las traducciones no las ha revisado ningún hablante nativo. |

<!-- /urtc-section:status_common -->

## 🎯 Resumen

El protocolo CAN del cabezal de herramienta, escrito una sola vez como datos, y todo lo que se deriva de él:

* [Especificación](spec/can_protocol.json): cada identificador con su dirección, regla de longitud, formato, herramientas y puertas, las cargas mágicas, los registros del esclavo y el subconjunto SLCAN, y qué implementaciones definen cada uno.
* [Contratos](docs/CONTRACTS.md): qué debe hacer una implementación, quién implementa qué hoy, y las lagunas y diferencias conocidas.
* [Formato de la especificación](docs/SPEC_FORMAT.md): las claves del archivo y cómo añadir o cambiar un identificador.
* [Migración](docs/MIGRATION.md): el orden en que cada repositorio puede adoptarlo y cómo una comprobación mantiene iguales las copias.
* [Tabla del protocolo](docs/PROTOCOL_TABLE.md): todos los identificadores en una tabla, generada a partir de la especificación.
* [Varios cabezales de herramienta en un bus](docs/MULTINODE.md): direccionamiento, descubrimiento y reglas de seguridad; implementados en el firmware de URTC tras un interruptor desactivado por defecto, probados solo en el ordenador y no probados en hardware.
* Ayudas de interfaz: `src/urtc_ui`: la lista de idiomas, las insignias de estado y el formato de identificadores, velocidades y tramas que los programas de escritorio pueden compartir (sin Qt; URTC-FLASHER y URTC-TESTER llevan una copia hecha con `vendor_copy.py --set ui`).
* Piezas de firmware: `firmware_base/urtc_crc8.h`, el CRC-8 de las tramas serie del rack y de la visión en un solo sitio (se copia con `vendor_copy.py --set firmware_base`), y `generated/urtc_fw_vectors.h`, los vectores que debe pasar el propio firmware (campos de versión, cargas mágicas, valores de comprobación del CRC-8) como tablas C (`--set fw_vectors`).
* La capa de trama y el limitador de frecuencia de los enlaces serie: `firmware_base/urtc_frame.h` (byte inicial, versión, longitud, completitud y CRC-8 de una trama cuyo byte de longitud está en una posición dada, y el camino inverso) y `firmware_base/urtc_rate_limiter.h` (el intervalo mínimo entre mensajes aceptados, a través del desbordamiento del contador de milisegundos), con una referencia en Python (`frame_layer.py`), vectores del limitador y una prueba en C que somete ambas cabeceras a cada vector de análisis del rack y del sensor de visión (se copian con `vendor_copy.py --set firmware_frame`)
* Un glosario de las expresiones que dicen varios programas: `spec/i18n/glossary.json` nombra cada una una sola vez, en los ocho idiomas, y lista las claves del flasher, el tester, Web Studio y el updater que deben decirla así (Cerrar, Actualizar, Limpiar, PID del calentador, Búsqueda de puertos ...); `tools/i18n_glossary.py` comprueba el archivo, comprueba los programas junto a este repositorio (no se tienen en cuenta las mayúsculas, los acentos ni la puntuación, pero sí una palabra distinta) y reescribe las líneas de los archivos `.lng` y `.json` que difieren; la comparación nocturna lo ejecuta
* Una sola fuente para los archivos de idioma: `spec/i18n/catalog/<programa>.json` guarda todos los textos del flasher, el tester, Web Studio y el updater en los ocho idiomas (un texto que nombra el glosario es una referencia a él); `tools/i18n_generate.py sync` escribe los archivos `.lng`, `.json` y `.py` de cada programa con un archivo de bloqueo (`urtc_i18n.lock.json`) y una prueba propia, y `check` (también en la comparación nocturna) falla cuando un archivo no es lo que genera el catálogo.
* La guía rápida dentro de los programas y las secciones de README que comparten: `help_text.py` (pasos cortos para cada uno de flasher, tester y updater en los ocho idiomas), `help_qt.py` y `qml/HelpDialog.qml` (la ventana de ayuda; se copian con `--set help` y `--set help_qml`), y `spec/readme/sections.json` con `tools/readme_sections.py` (el Estado del proyecto de cada programa y las partes que comparten varios README, escritas una sola vez en los ocho idiomas y colocadas entre comentarios marcadores en su lugar de la estructura; `check` corre en la comparación nocturna)
* La aserción de las pruebas en el host del firmware: `firmware_base/urtc_test.h` contiene `TEST_ASSERT`, la macro que el firmware del rack, de la herramienta de visión y del cabezal definían tres veces; cada repositorio la copia con `vendor_copy.py --set firmware_test` y conserva su propio `test_runner.h` con sus suites.
* La cabecera de imagen: `firmware_base/urtc_image_header.h` (una cabecera de 32 bytes delante de una imagen de firmware con el hardware al que va dirigida, la versión en cuatro componentes, la longitud y el CRC-32, y la comprobación de una imagen entera), su referencia `src/urtc_common/image_header.py` y los vectores compartidos (`conformance/image_header_vectors.json`, `generated/image_header_vectors.h`); la cabecera también puede ir dentro de la imagen que se graba, en el desplazamiento fijo `0x200` (`conformance/image_header_embedded_vectors.json`, `generated/image_header_embedded_vectors.h`), sellada tras el enlazado con `tools/stamp_image.py seal` y leída por todas las herramientas con una sola decisión y un interruptor de compatibilidad; la firma de una versión es un registro aparte (`docs/IMAGE_HEADER.md`).
* Identidad del bootloader y autenticación de imágenes: `firmware_base/urtc_ed25519.h`, `urtc_auth.h` y `urtc_bl_select.h` (un verificador Ed25519, la decisión de instalar una imagen firmada con contador anti-retroceso y el direccionamiento de un bootloader por su número de serie en un bus con varios cabezales), sus referencias en Python y los vectores compartidos; véase [docs/BOOTLOADER_AUTH.md](docs/BOOTLOADER_AUTH.md). El bootloader principal del firmware usa la comprobación de imágenes y la selección por número de serie.
* Rotación de la clave de firma y estrategia de pruebas: `src/urtc_common/key_rotation.py` es la regla de referencia para anunciar dos huellas de clave a la vez (tramas `0x7ED`, estado en `0x7EB`) dentro de una ventana de rotación que es un parámetro, ajustada a `conformance/key_rotation_vectors.json`; las pruebas de propiedades de los validadores y el método de la ejecución local de mutación están en [docs/TESTING_STRATEGY.md](docs/TESTING_STRATEGY.md). La parte del bootloader de la ventana está implementada en URTC pero apagada por defecto (`URTC_BL_ROTATION_COMMAND`), probada en el host y nunca ejecutada en una placa.
* [Vectores de conformidad](conformance/can_vectors.json): los bytes que toda implementación debe reproducir: cada formato, los rechazos y los flujos SLCAN.
* [Perfiles de herramienta](spec/tools.json): los 25 perfiles de herramienta (límites, watchdog, pines, placa de expansión) y los controles, lecturas y órdenes del panel de cada herramienta como dato; `generate_tools.py` escribe las tablas de TypeScript y Python y [la tabla de herramientas](docs/TOOLS_TABLE.md). También: el lector de la caja negra con exportación a CSV y JSON (`blackbox.py`), el simulador del rack (`rack_sim.py`), tramas para probar una placa con fuzzing hechas desde la especificación (`fuzz.py`) y la [tabla de compatibilidad](docs/COMPATIBILITY.md) de una release, hecha desde `spec/versions.json`; y la [tabla de estado](docs/STATUS.md) de lo que ya se ha ejecutado y de lo que falta, hecha desde los manifiestos de los repositorios (`status_table.py`).
* [Configuración libre de un cabezal](docs/FREE_TOOL.md): qué hace un rack con un cabezal cuyos puentes de ID (jumpers) leen `0x1F`: pregunta (`0x1A3`), comprueba la respuesta y usa la identidad como la de un cabezal leído por puentes; hasta entonces el cabezal queda en estado seguro. Modelado en `rack_sim.py`, con vectores compartidos (`conformance/rack_vectors.json`) que el firmware del rack reproduce.
* [Escenarios del bus simulado](docs/BUS_SCENARIOS.md): los fallos de un bus CAN en un archivo JSON (`urtc-scenario/1`): tramas perdidas, repetidas, desordenadas, retrasadas, perdidas en ráfagas o recortadas, un nodo que calla o rechaza una orden con su motivo y un cabezal en configuración libre que responde a `0x1A3` y `0x1A2` de distintas maneras. `bus_scenario.py` comprueba el archivo con rigor, lo aplica a cualquier transporte simulado y genera escenarios de prueba desde una semilla; la misma semilla da las mismas tramas. Desactivado salvo que se pida; el flasher y el tester ejecutan sus planes contra él con `--scenario` y dejan un registro de evidencia que dice que fue una simulación.
* [Barridos de los simuladores](docs/FAULT_SWEEPS.md): `fault_sweep.py` ejecuta fallos de bus con semilla (tramas perdidas, repetidas, desordenadas, retrasadas, recortadas, un maestro callado) contra la regla con la que un cabezal sigue la parada y comprueba que un fallo solo puede dejarlo más seguro, guardando la semilla de todo caso que rompa una regla; `sensitivity_sweep.py` varía las tolerancias, la pérdida de calor y la posición del sensor del soldador simulado e informa de lo que sale de sus límites, en Markdown, CSV o JSON. Desactivado salvo que se llame, con sus rangos en archivos JSON; solo simulación.
* **Placa virtual y enlaces complementarios:** `virtual_board.py` sirve una placa tras un adaptador SLCAN en un puerto TCP (`python -m urtc_common.virtual_board`); escribe `socket://127.0.0.1:7777` donde una herramienta pide un puerto serie y el flasher, el tester y la pasarela funcionan de extremo a extremo sin hardware. Con `--firmware-repo DIR` (una copia del repositorio URTC) compila la placa virtual del propio firmware y se conecta a ella, dentro de WSL en Windows, de modo que los programas se pueden probar contra la ruta de recepción real del firmware. Con `--firmware-bootloader` se conecta en su lugar al gemelo del bootloader (el C real del bootloader de la placa principal en el host), de modo que una actualización se puede grabar a través del código que la acepta o la rechaza. `sensor_frame.py` es la referencia de la trama del sensor de visión; ella y la trama serie del rack son la versión 2, big-endian como el bus, con sus vectores (`conformance/sensor_vectors.json`, `generated/sensor_vectors.h`).
* **Autoactualización desde un paquete firmado:** `self_update.py` es todo el flujo para un programa que se actualiza solo desde una release de GitHub, sin red ni ventana propias (quien lo llama pasa la descarga y el progreso): ofrece solo una versión estrictamente mayor con paquete para la plataforma, descarga solo de los servidores de descargas de releases de GitHub, comprueba el tamaño anunciado, el SHA-256 y la firma Ed25519 de `urtc-pkg/1|app|versión|plataforma|sha256|tamaño` con la clave fijada en el programa, extrae sin salir nunca de la carpeta (sin `..`, ruta absoluta, enlace ni dispositivo), se niega a instalar mientras una operación en el bus está en curso, conserva las dos últimas releases, vuelve atrás sola si el primer arranque falla y registra cada paso. Solo biblioteca estándar; se copia con `vendor_copy.py --set update`.
* **El menú «Buscar actualización» de los programas, listo para dibujar:** `update_service.py` contiene las opciones (todas conservadoras: ninguna comprobación si la persona no la pide, `auto_check` apagado, `require_confirmation` encendido, ninguna opción para saltarse la suma de verificación o la firma ni para añadir un servidor; ajustes y variables `URTC_UPDATE_*`, el entorno manda y `lowering_warnings` avisa cuando una ejecución baja una protección), la clave Ed25519 de las releases fijada con su identificador y los pasos `check` / `prepare` / `install` / `rollback`; `update_controller.py` es la máquina de estados que una ventana dibuja (comprobando, disponible, descargando, listo, instalando, instalado, con progreso y error codificado) e instala solo tras `confirm_install`; `launcher.py` arranca la release a la que apunta `current.txt` y vuelve a la anterior si falla un primer arranque; `tools/make_update_package.py` construye el `.zip` / `.tar.gz` reproducible de una release con su `.sha256` y su `.sig` y lo comprueba con la clave fijada. Se copia con `vendor_copy.py --set update`.
* **Herramientas:** `generate_constants.py` escribe la cabecera C, el módulo TypeScript, el módulo Python y la tabla (`--check` compara), `make_conformance.py` escribe los vectores (`--check`), `vendor_copy.py` copia partes a otro repositorio con un archivo de bloqueo y comprueba la copia, y `ci_validate.py` es la comprobación compartida de los repositorios. `make_glance.py` de URTC-DOCS escribe la tabla De un vistazo.
* **Paquete instalable:** cada release adjunta un paquete wheel de Python firmado (`urtc-common`, no está en PyPI), un archivo de código fuente firmado y la cabecera C generada, también firmada, construidos de forma reproducible por `make_release_artifacts.py` (`build`, `verify`, `reproduce`, `smoke`); la firma es la de las releases, en la que ya confían los programas. Véase [la guía](docs/PACKAGE.md). `generate_canbus_doc.py` escribe las tablas de referencia de `docs/CANBUS.TXT` del repositorio del firmware a partir de la especificación (la prosa que las rodea no se toca, `--check` compara).

- **Registros de evidencia y su historial:** `evidence.py` escribe y comprueba los registros (`urtc-evidence/1`, [docs/EVIDENCE.md](docs/EVIDENCE.md)); `evidence_history.py` lista los de una carpeta, el más reciente primero, cada uno comprobado; `evidence_history_qt.py`, `qml/EvidenceHistoryDialog.qml` y `evidence_history_strings.py` (ocho idiomas) son la ventana Historial que comparten URTC-FLASHER, URTC-TESTER y URTC-UPDATER (se copia con `vendor_copy.py --set history_qt` y `--set history_qml`).

- **Notas de una versión:** `tools/changelog_section.py VERSION [--heading] [--compat]` imprime la sección del CHANGELOG de una versión y, con `--compat`, la tabla de compatibilidad de `docs/COMPATIBILITY.md` a continuación; los programas llevan una copia (`vendor_copy.py --set release_notes`, con `--set compat` para la tabla) para que el cuerpo de su versión tenga la misma forma.

## 🧩 Papel en URTC

URTC-COMMON es el lugar donde el protocolo CAN del cabezal de herramienta se escribe una sola vez, como datos, para que el firmware, URTC-FLASHER, URTC-TESTER y URTC-WEB-STUDIO dejen de mantener cuatro lecturas distintas de la misma prosa. Contiene la especificación, lo que se genera a partir de ella, los vectores que toda implementación debe reproducir y la capa de transporte que comparten las dos herramientas Python. Por sí solo no cambia el comportamiento de ninguna: cada repositorio lo adopta paso a paso (véase docs/MIGRATION.md).

## 🏛️ Arquitectura

<p align="center">
  <img src="images/architecture.svg" alt="Arquitectura de URTC-COMMON: quién lo usa, qué contiene y de qué depende" width="100%">
</p>

Cómo encajan las partes de este repositorio: quién lo usa, qué contiene y de qué depende. La imagen se dibuja desde `docs/architecture.json` y se comprueba contra el código.

<!-- urtc-section:screenshots -->
## 🖼️ Capturas de pantalla

Capturadas en un banco de pruebas con datos de ejemplo inventados y sin ninguna instalación real detrás.

<p align="center">
  <img src="images/screenshots/conformance-and-describe.png" alt="La línea de órdenes del protocolo" width="100%">
</p>

<p align="center"><em>Los vectores compartidos ejecutados contra el paquete, y tres identificadores explicados byte a byte.</em></p>
<!-- /urtc-section:screenshots -->

## 🚀 Inicio rápido

**Requisitos:** Python 3.10 o superior; pytest y jsonschema para las pruebas; Node 22.18 o superior para ejecutar el TypeScript generado contra los vectores (opcional)

```bash
python tools/generate_constants.py --check           # los archivos C, TypeScript y Python y la tabla están al día
python tools/make_conformance.py --check             # los vectores están al día
python -m urtc_common.cli conformance                # este paquete reproduce todos los vectores
python tools/vendor_copy.py check TARGET --source .  # una copia en otro repositorio no se ha editado a mano ni se ha quedado atrás
python -m pytest tests -q                            # las pruebas unitarias y la comparación con los repositorios junto a este
python -m mypy                                       # la comprobación de tipos de urtc_common y urtc_ui
```

## 🧪 Pruebas

La suite tiene 3913 pruebas (`python -m pytest tests -q`). Comprueban la especificación contra su esquema, los archivos generados en C, TypeScript y Python contra lo que escriben los generadores, los vectores de conformidad en Python, en TypeScript con Node y en C con un compilador del host, el códec SLCAN y los transportes con simulaciones, la placa virtual, el flujo de autoactualización firmada y la comparación con los repositorios que estén junto a este. Algunas pruebas se omiten si falta una herramienta opcional (Node, un compilador de C, PySide6) o un repositorio vecino. `python -m mypy` revisa los tipos del paquete.

### Operación y herramientas

* **Primer arranque de un programa actualizado:** `python -m urtc_common.launcher ROOT [-- arguments]` ejecuta la versión a la que apunta `current.txt` y vuelve por sí solo a la anterior si el primer arranque falla (termina con error antes de que el programa avise con `mark_started`). Si se pone `URTC_UPDATE_FIRST_START_MIN_S` a un número de segundos mayor que cero, también se da por fallido un primer arranque que termina con código 0 antes de ese tiempo; sin definir, con 0 o con un valor negativo no cambia nada, así que un programa de línea de órdenes que termina pronto a propósito no se ve afectado.

## 🏗️ Compilación y publicación

`build.sh` / `build.bat` instalan el paquete y ejecutan las pruebas; `build-test.sh` / `build-test.bat` comprueban sin cambiar ninguna versión; `run.sh` / `run.bat` arrancan la línea de comandos (`conformance`, `describe`, `decode`, `slcan`). Cada release adjunta un paquete wheel de Python firmado (`urtc-common`, no está en PyPI), un archivo de código fuente firmado y la cabecera C generada firmada, construidos de forma reproducible por `tools/make_release_artifacts.py` (`build`, `verify`, `reproduce`, `smoke`); consulta [la guía del paquete](docs/PACKAGE.md).

## 📂 Estructura del repositorio

<p align="center">
  <img src="images/repository-structure.svg" alt="Estructura del repositorio URTC-COMMON" width="100%">
</p>

<details>
<summary>Versión en texto del árbol</summary>

```text
URTC-COMMON/
├── spec/                                            la especificación, los perfiles de herramienta, las versiones y el catálogo de textos
├── src/urtc_common/                                 el paquete Python: protocolo, SLCAN, transportes, placa virtual y autoactualización
├── tools/                                           generadores con --check, vendor_copy.py y las comprobaciones de CI compartidas
├── docs/                                            contratos, formato, guía de migración y tablas generadas
├── conformance/                                     los vectores compartidos
├── generated/                                       cabecera C, módulo TypeScript y cabeceras de vectores
├── firmware_base/                                   partes en C que comparten los repositorios de firmware
├── qml/                                             ventanas Qt Quick que comparten los programas
├── tests/                                           pruebas unitarias y la comparación con los repositorios vecinos
├── .github/                                         flujo de CI y plantillas de issues y pull requests
├── images/                                          banner, icono, imágenes y capturas del README
├── build.sh build.bat                               scripts de compilación
├── build-test.sh build-test.bat                     scripts de compilación y pruebas que no cambian nada en el repositorio
├── test.sh test.bat                                 ejecutan las pruebas
├── run.sh run.bat                                   arrancan el programa
├── urtc.project.json                                manifiesto: versión, papel, madurez y comando de compilación
├── CHANGELOG.md                                     qué cambió en cada versión
├── SECURITY.md SUPPORT.md LICENSE                   política de seguridad, soporte y licencia
├── NOTICE                                           licencias de las partes de terceros que incluye
├── CONTRIBUTING.md CODE_OF_CONDUCT.md               cómo contribuir y código de conducta
├── .gitattributes .gitignore                        ajustes de Git
├── bump_version.py bump_manifest_version.py         scripts que suben la versión
└── pyproject.toml requirements-dev.lock ruff.toml   paquete, herramientas fijadas y ajustes de lint
```

</details>

## 🗺️ Hoja de ruta y límites conocidos

**Límites conocidos hoy**

* Nada de esto se ha ejecutado contra una placa ni un adaptador CAN: los transportes se prueban con simulaciones y la especificación dice, para cada identificador, qué implementaciones lo definen, de modo que las lagunas se ven.
* Cada repositorio toma solo las partes que necesita, como copias bloqueadas; lo que no toma lo sigue escribiendo a mano (véase docs/MIGRATION.md).
* Las pruebas que comparan la especificación con los demás repositorios leen su texto cuando están clonados junto a este, y se omiten si no lo están.

**Siguiente**

* Llevar cada repositorio a la especificación paso a paso ([guía de migración](docs/MIGRATION.md)).

## 🌍 Idiomas

El README y los textos existen en inglés, español, francés, italiano, alemán, chino, japonés y portugués de Portugal.

## 🔗 Proyectos relacionados

URTC se compone de repositorios independientes, cada uno con su versión, sus pruebas y su README. Esta es la familia, por grupos:

* **URTC Tool Platform:**
  * [URTC](https://github.com/JuanenRac/URTC) - firmware de la placa del cabezal de herramienta (25 perfiles de herramienta, bootloader CAN) y la referencia del protocolo CAN.
  * **URTC-COMMON** (este repositorio) - el protocolo CAN escrito una sola vez como datos (especificación, tablas generadas, vectores de conformidad) y el código que comparten los programas.
  * [URTC-FLASHER](https://github.com/JuanenRac/URTC-FLASHER) - herramienta de escritorio que actualiza el firmware de la placa por CAN o por SWD/JTAG.
  * [URTC-GATEWAY](https://github.com/JuanenRac/URTC-GATEWAY) - pasarela delante del bus CAN: solo deja pasar los identificadores de una lista, limita su frecuencia y pide una clave de sesión.
  * [URTC-SMART-RACK](https://github.com/JuanenRac/URTC-SMART-RACK) - lógica en C independiente del hardware y protocolo de órdenes para un soporte de herramientas con precalentamiento y seguimiento del ciclo de vida.
  * [URTC-TESTER](https://github.com/JuanenRac/URTC-TESTER) - tester de escritorio del bus CAN en vivo que muestra los controles y la telemetría del perfil de herramienta que informa una placa.
  * [URTC-VISION-TOOL](https://github.com/JuanenRac/URTC-VISION-TOOL) - protocolo de tramas de sensor en C y un acompañante en Python térmico/RGB para un cabezal de inspección.
  * [URTC-WEB-STUDIO](https://github.com/JuanenRac/URTC-WEB-STUDIO) - aplicación de navegador que graba y prueba la placa por Web Serial y SLCAN, sin instalar nada.
* **Ecosystem Operations:**
  * [URTC-DEVTOOLS](https://github.com/JuanenRac/URTC-DEVTOOLS) - las herramientas de repositorio compartidas de la familia como un conjunto con versión y un archivo de bloqueo que distingue una copia editada de una desfasada.
  * [URTC-DOCS](https://github.com/JuanenRac/URTC-DOCS) - arquitectura, interfaces, línea base de seguridad y catálogo generado del ecosistema, más las herramientas que comparan todos los repositorios.
  * [URTC-UPDATER](https://github.com/JuanenRac/URTC-UPDATER) - herramienta de escritorio que detecta, instala y actualiza los repositorios de la familia URTC, una acción explícita cada vez.

**Proyectos hermanos (independientes, con la misma base y herramientas):**

* **[HYDRA-UMC-DOCS](https://github.com/JuanenRac/HYDRA-UMC-DOCS)** - proyecto hermano: el centro de documentación de HYDRA-UMC, un ecosistema independiente que comparte base y herramientas con este
* **[ARMOR-DOCS](https://github.com/JuanenRac/ARMOR-DOCS)** - proyecto hermano: el centro de documentación de A.R.M.O.R., el ecosistema de seguridad, también independiente y sobre la misma base
* **[JuanenRac](https://github.com/JuanenRac/JuanenRac)** - el perfil y el panel de estado de todos los ecosistemas

## 📚 Documentación

Dónde leer más:

* [Contratos: qué debe hacer cada implementación y las lagunas conocidas](docs/CONTRACTS.md)
* [Formato de la especificación y cómo cambiarla](docs/SPEC_FORMAT.md)
* [Migración: cómo la adopta cada repositorio](docs/MIGRATION.md)
* [Tabla del protocolo: cada identificador y quién lo implementa](docs/PROTOCOL_TABLE.md)
* [Varios cabezales de herramienta en un bus](docs/MULTINODE.md)
* [Registro de cambios de este repositorio](CHANGELOG.md)
* [Licencia (GPL-3.0-or-later)](LICENSE)
* Preguntas, ideas e informes: electrohobby3d@gmail.com

## 🤝 Contribuir y comunidad

* Antes de una pull request ejecuta `URTC_CI=1 python tools/ci_validate.py`: debe pasar. Consulta [CONTRIBUTING.md](CONTRIBUTING.md) y el [código de conducta](CODE_OF_CONDUCT.md).
* El README existe en ocho idiomas: un cambio en el texto se hace en los ocho archivos, y las secciones compartidas con otros repositorios las escribe `tools/readme_sections.py` de URTC-COMMON.
* No describas como funcionando en una placa lo que solo se ha compilado.
* Informa de una vulnerabilidad en privado: [SECURITY.md](SECURITY.md). Preguntas, ideas e informes: electrohobby3d@gmail.com ([SUPPORT.md](SUPPORT.md)).

## 👤 AUTOR

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 LICENCIA

GPL-3.0-or-later - véase [LICENSE](LICENSE).
