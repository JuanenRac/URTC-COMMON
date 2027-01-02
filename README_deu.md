<!-- =============================================================================
URTC-COMMON
Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/URTC_COMMON_BANNER.svg" alt="URTC-COMMON banner" width="100%">
</p>

# 🧩 URTC-COMMON

<p align="center"><a href="README.md">🇺🇸 English</a> | <a href="README_spa.md">🇪🇸 Español</a> | <a href="README_fra.md">🇫🇷 Français</a> | <a href="README_ita.md">🇮🇹 Italiano</a> | 🇩🇪 <b>Deutsch</b> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | <a href="README_por.md">🇵🇹 Português</a></p>

### Das CAN-Protokoll als Daten: Spezifikation, generierte Codecs, Konformitätsvektoren und gemeinsame Transporte

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Format-JSON%20%2B%20Python-083fa1.svg" alt="Format">
  <img src="https://img.shields.io/badge/Languages-8-00E5FF.svg" alt="Languages">
  <img src="https://img.shields.io/badge/Version-0.4.0-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Tests-3969-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Maturity-functional-0F6CBD.svg" alt="Maturity">
</p>

---

**Ehrlicher Zwischenstand: Was heute wirklich läuft:** dieses Repository enthält eine Spezifikation, Generatoren, Testvektoren und eine kleine Python-Bibliothek. Alles läuft und wird in der CI getestet, und URTC, URTC-FLASHER, URTC-TESTER, URTC-UPDATER, URTC-WEB-STUDIO, URTC-GATEWAY, URTC-SMART-RACK und URTC-VISION-TOOL führen Kopien von Teilen davon, deren Unverändertheit eine Sperrdatei prüft; was ein Repository nicht von hier übernimmt, schreibt es weiterhin von Hand. Die Tests, die die Spezifikation mit diesen Kopien vergleichen, lesen deren Text, wenn die Repositories neben diesem geklont sind, und werden übersprungen, wenn nicht. Nichts davon wurde gegen eine Platine oder einen CAN-Adapter ausgeführt: Die Transporte werden mit Attrappen getestet, und die Spezifikation nennt für jeden Identifier, welche Implementierungen ihn definieren, sodass die Lücken sichtbar sind, statt als gelöst angenommen zu werden.

---

> **Stand von Sicherheit (Safety) und Security:** Dieses Ökosystem ist kein zertifiziertes Sicherheitssystem, und die Werkzeugkopfplatine wurde bisher nur auf der Werkbank erprobt, nicht im täglichen Einsatz. Der Haupt-Bootloader prüft Firmware-Images mit CRC32 und einem Ed25519-Eintrag gegen eine Tabelle öffentlicher Schlüssel und speichert kein Geheimnis; offizielle Releases sind mit dem Image-Signaturschlüssel der Releases signiert, Bench-Builds vertrauen dagegen einem öffentlichen Entwicklungsschlüssel (`signing_key_kind: dev`), sodass jeder ein von einem Bench-Bootloader akzeptiertes Image erzeugen kann; der Stopp über CAN, mehrere Köpfe an einem Bus und das Werkzeugmagazin wurden nicht auf Platinen erprobt. Lesen Sie die [Sicherheitsbasis](https://github.com/JuanenRac/URTC-DOCS/blob/main/docs/SECURITY_BASELINE.md) und das [Bedrohungsmodell](https://github.com/JuanenRac/URTC-DOCS/blob/main/docs/THREAT_MODEL.md), bevor Sie sich bei der Sicherheit einer Person auf eine Aussage in diesem Repository verlassen.

## 📋 Auf einen Blick

| | |
|---|---|
| Version | `0.4.0` |
| Reifegrad | Funktionsfähig |
| Tests | 3969 |
| Technik | JSON / Python |
| Auf echter Hardware | Nur simuliert: gegen Emulatoren, Attrappen oder Simulatoren getestet; für diese Version ist kein Lauf auf echter Hardware vermerkt |

**Weiter zu:** [Überblick](#-überblick) · [Architektur](#-architektur) · [Schnellstart](#-schnellstart) · [Tests](#-tests) · [Struktur](#-struktur-des-repositorys) · [Verwandte](#-verwandte-projekte)

<!-- urtc-section:status_common -->
## 🚦 Projektstatus

🟢 fertig und überprüft · 🟡 funktioniert, mit bekannten Grenzen · 🟠 halb fertig oder nicht überprüft · 🔴 nicht gemacht oder funktioniert nicht. Nichts ist grün, wenn es nie auf echter Hardware lief.

| Teil | Status | Was das Repository belegen kann |
| --- | :---: | --- |
| Software | 🟡 | Gemeinsamer Code der anderen Programme; nur durch Tests am PC geprüft. |
| Tests | 🟢 | Die Testsuite besteht bei jedem Push in der CI. |
| Sicherheit | 🟡 | Releases werden mit Ed25519 signiert und vor der Nutzung geprüft; der Umgang mit den Schlüsseln wurde von niemand anderem geprüft. |
| Schnittstelle und Protokolle | 🟡 | Die angebotenen Routen oder Nachrichten sind dokumentiert und mit einem Client getestet; noch nicht jeder Client hat sie benutzt |
| Bereitstellung | 🟠 | Als Release veröffentlicht; die Installation auf einem frischen Rechner ist dokumentiert, aber nicht vermerkt |
| Dokumentation | 🟡 | README in acht Sprachen und Referenzdokumente; die Übersetzungen wurden nicht von Muttersprachlern geprüft. |

<!-- /urtc-section:status_common -->

## 🎯 Überblick

Das CAN-Protokoll des Werkzeugkopfs, einmal als Daten geschrieben, und alles, was daraus folgt:

* [Spezifikation](spec/can_protocol.json): jeder Identifier mit Richtung, Längenregel, Aufbau, Werkzeugen und Sperren, die magischen Nutzlasten, die Slave-Register und die SLCAN-Teilmenge, und welche Implementierungen jeden einzelnen definieren.
* [Verträge](docs/CONTRACTS.md): was eine Implementierung tun muss, wer heute was implementiert, und die bekannten Lücken und Unterschiede.
* [Spezifikationsformat](docs/SPEC_FORMAT.md): die Schlüssel der Datei und wie ein Identifier hinzugefügt oder geändert wird.
* [Migration](docs/MIGRATION.md): die Reihenfolge, in der jedes Repository sie übernehmen kann, und wie eine Prüfung die Kopien gleich hält.
* [Protokolltabelle](docs/PROTOCOL_TABLE.md): alle Identifier in einer Tabelle, aus der Spezifikation erzeugt.
* [Mehrere Werkzeugköpfe an einem Bus](docs/MULTINODE.md): Adressierung, Erkennung und Sicherheitsregeln; in der URTC-Firmware hinter einem standardmäßig ausgeschalteten Schalter umgesetzt, nur auf dem Rechner getestet und nicht an Hardware erprobt.
* Hilfen für die Oberfläche: `src/urtc_ui`: die Sprachliste, Statusabzeichen und die Formatierung von Identifiern, Bitraten und Frames, die die Desktop-Programme gemeinsam nutzen können (ohne Qt; URTC-FLASHER und URTC-TESTER tragen eine mit `vendor_copy.py --set ui` erstellte Kopie).
* Firmware-Bausteine: `firmware_base/urtc_crc8.h`, das CRC-8 der seriellen Frames von Rack und Vision an einer Stelle (kopiert mit `vendor_copy.py --set firmware_base`), und `generated/urtc_fw_vectors.h`, die Vektoren, die die Firmware selbst bestehen muss (Versionsfelder, magische Nutzlasten, Prüfwerte des CRC-8) als C-Tabellen (`--set fw_vectors`).
* Frame-Schicht und Ratenbegrenzer der seriellen Verbindungen: `firmware_base/urtc_frame.h` (Startbyte, Version, Länge, Vollständigkeit und CRC-8 eines Frames, dessen Längenbyte an einer vorgegebenen Stelle sitzt, und der Weg zurück) und `firmware_base/urtc_rate_limiter.h` (der Mindestabstand zwischen angenommenen Nachrichten, über den Überlauf des Millisekundenzählers hinweg), mit einer Python-Referenz (`frame_layer.py`), Vektoren des Ratenbegrenzers und einem C-Test, der beide Header gegen jeden Auswertungsvektor des Racks und des Vision-Sensors prüft (kopiert mit `vendor_copy.py --set firmware_frame`)
* Ein Glossar der Formulierungen, die mehrere Programme verwenden: `spec/i18n/glossary.json` nennt jede einmal in den acht Sprachen und listet die Schlüssel von Flasher, Tester, Web-Studio und Updater, die sie so sagen müssen (Schließen, Aktualisieren, Leeren, Heizungs-PID, Portsuche ...); `tools/i18n_glossary.py` prüft die Datei, prüft die Programme neben diesem Repository (Groß- und Kleinschreibung, Akzente und Satzzeichen werden ignoriert, ein anderes Wort nicht) und schreibt die abweichenden Zeilen der `.lng`- und `.json`-Dateien um; der nächtliche Vergleich führt es aus
* Eine Quelle für die Sprachdateien: `spec/i18n/catalog/<Programm>.json` enthält alle Texte von Flasher, Tester, Web-Studio und Updater in den acht Sprachen (ein Text, den das Glossar nennt, ist ein Verweis darauf); `tools/i18n_generate.py sync` schreibt die `.lng`-, `.json`- und `.py`-Dateien jedes Programms mit einer Sperrdatei (`urtc_i18n.lock.json`) und einem eigenen Test, und `check` (auch im nächtlichen Vergleich) schlägt fehl, wenn eine Datei nicht das ist, was der Katalog erzeugt.
* Die Kurzanleitung in den Programmen und die gemeinsamen README-Abschnitte: `help_text.py` (je einige kurze Schritte für Flasher, Tester und Updater in den acht Sprachen), `help_qt.py` und `qml/HelpDialog.qml` (das Hilfefenster; kopiert mit `--set help` und `--set help_qml`) sowie `spec/readme/sections.json` mit `tools/readme_sections.py` (der Projektstatus jedes Programms und die Teile, die mehrere README-Dateien teilen, einmal in den acht Sprachen geschrieben und zwischen Markierungskommentare an ihren Platz im Aufbau gesetzt; `check` läuft im nächtlichen Vergleich)
* Die Assertion der Host-Tests der Firmware: `firmware_base/urtc_test.h` enthält `TEST_ASSERT`, das Makro, das die Firmware von Rack, Vision-Tool und Werkzeugkopf dreimal definiert hatte; jedes Repository kopiert es mit `vendor_copy.py --set firmware_test` und behält sein eigenes `test_runner.h` mit seinen Suiten.
* Der Image-Header: `firmware_base/urtc_image_header.h` (ein 32-Byte-Header vor einem Firmware-Image mit der Zielhardware, der Version in vier Komponenten, der Länge und dem CRC-32 sowie die Prüfung eines ganzen Images), seine Referenz `src/urtc_common/image_header.py` und die gemeinsamen Vektoren (`conformance/image_header_vectors.json`, `generated/image_header_vectors.h`); der Header kann auch im geflashten Image selbst am festen Offset `0x200` liegen (`conformance/image_header_embedded_vectors.json`, `generated/image_header_embedded_vectors.h`), nach dem Linken mit `tools/stamp_image.py seal` versiegelt und von allen Werkzeugen mit einer einzigen Entscheidung und einem Kompatibilitätsschalter gelesen; die Signatur eines Releases ist ein eigener Datensatz (`docs/IMAGE_HEADER.md`).
* Bootloader-Identität und Image-Authentifizierung: `firmware_base/urtc_ed25519.h`, `urtc_auth.h` und `urtc_bl_select.h` (ein Ed25519-Prüfer, die Entscheidung, ein signiertes Image mit Rollback-Zähler zu installieren, und die Adressierung eines Bootloaders über seine Seriennummer an einem Bus mit mehreren Köpfen), ihre Python-Referenzen und gemeinsame Vektoren; siehe [docs/BOOTLOADER_AUTH.md](docs/BOOTLOADER_AUTH.md). Der Haupt-Bootloader der Firmware nutzt die Image-Prüfung und die Auswahl über die Seriennummer.
* Rotation des Signaturschlüssels und Teststrategie: `src/urtc_common/key_rotation.py` ist die Referenzregel, um innerhalb eines Rotationsfensters, das ein Parameter ist, zwei Schlüssel-Fingerabdrücke gleichzeitig anzukündigen (Frames `0x7ED`, Status auf `0x7EB`), abgeglichen mit `conformance/key_rotation_vectors.json`; die eigenschaftsbasierten Tests der Prüfer und die Methode des lokalen Mutationslaufs stehen in [docs/TESTING_STRATEGY.md](docs/TESTING_STRATEGY.md). Die Bootloader-Seite des Fensters ist in URTC umgesetzt, aber standardmäßig aus (`URTC_BL_ROTATION_COMMAND`), auf dem Host getestet und nie auf einer Platine gelaufen.
* [Konformitätsvektoren](conformance/can_vectors.json): die Bytes, die jede Implementierung reproduzieren muss: jeder Aufbau, die Ablehnungen und die SLCAN-Datenströme.
* [Werkzeugprofile](spec/tools.json): die 25 Werkzeugprofile (Grenzen, Watchdog, Pins, Erweiterungsplatine) sowie die Bedienelemente, Messwerte und Befehle jedes Werkzeugfelds als Daten; `generate_tools.py` schreibt die TypeScript- und Python-Tabellen und [die Werkzeugtabelle](docs/TOOLS_TABLE.md). Außerdem: der Leser der Blackbox mit CSV- und JSON-Export (`blackbox.py`), der Rack-Simulator (`rack_sim.py`), aus der Spezifikation erzeugte Frames zum Fuzzing einer Platine (`fuzz.py`) und die [Kompatibilitätstabelle](docs/COMPATIBILITY.md) einer Version, erzeugt aus `spec/versions.json`; und die [Statustabelle](docs/STATUS.md) dessen, was gelaufen ist und was noch aussteht, erzeugt aus den Manifesten der Repositories (`status_table.py`).
* [Freie Konfiguration eines Kopfes](docs/FREE_TOOL.md): was ein Rack mit einem Kopf tut, dessen ID-Jumper `0x1F` lesen: Es fragt nach (`0x1A3`), prüft die Antwort und verwendet die Identität wie die eines per Jumper gelesenen Kopfes; bis dahin bleibt der Kopf im sicheren Zustand. Modelliert in `rack_sim.py`, mit gemeinsamen Vektoren (`conformance/rack_vectors.json`), die die Rack-Firmware nachspielt.
* [Szenarien für den simulierten Bus](docs/BUS_SCENARIOS.md): die Fehler eines CAN-Busses in einer JSON-Datei (`urtc-scenario/1`): Frames gehen verloren, werden wiederholt, vertauscht, verzögert, in Bursts verloren oder verkürzt, ein Knoten schweigt oder lehnt einen Befehl mit Grund ab, und ein Kopf in freier Konfiguration antwortet auf `0x1A3` und `0x1A2` auf unterschiedliche Weise. `bus_scenario.py` prüft die Datei streng, wendet sie auf jeden simulierten Transport an und erzeugt aus einem Seed Testszenarien; derselbe Seed ergibt dieselben Frames. Standardmäßig aus; Flasher und Tester führen ihre Pläne mit `--scenario` dagegen aus und hinterlassen einen Nachweis, der festhält, dass es eine Simulation war.
* [Durchläufe der Simulatoren](docs/FAULT_SWEEPS.md): `fault_sweep.py` lässt Busfehler mit Seed (verlorene, wiederholte, vertauschte, verzögerte, verkürzte Frames, ein schweigender Master) gegen die Regel laufen, mit der ein Kopf dem Stopp folgt, und prüft, dass ein Fehler ihn nur sicherer machen kann; der Seed jedes Falls, der eine Regel bricht, wird behalten; `sensitivity_sweep.py` variiert Toleranzen, Wärmeverlust und Sensorlage des simulierten Lötkolbens und meldet, was seine Grenzen verlässt, als Markdown, CSV oder JSON. Standardmäßig aus, Bereiche in JSON-Dateien; nur Simulation.
* **Virtuelle Platine und Begleitverbindungen:** `virtual_board.py` stellt eine Platine hinter einem SLCAN-Adapter an einem TCP-Port bereit (`python -m urtc_common.virtual_board`); wo ein Werkzeug einen seriellen Port verlangt, `socket://127.0.0.1:7777` eingeben, und Flasher, Tester und Gateway laufen ohne Hardware durchgängig. Mit `--firmware-repo DIR` (einer Kopie des URTC-Repositorys) baut sie die virtuelle Platine der Firmware selbst und verbindet sich mit ihr, unter Windows innerhalb von WSL, sodass die Programme gegen den echten Empfangspfad der Firmware ausprobiert werden können. Mit `--firmware-bootloader` verbindet sie sich stattdessen mit dem Zwilling des Bootloaders (dem echten C des Bootloaders der Hauptplatine auf dem Host), sodass ein Update durch den Code eingespielt werden kann, der es annimmt oder ablehnt. `sensor_frame.py` ist die Referenz des Sensor-Frames des Vision-Kopfes; er und der serielle Frame des Racks sind Version 2, Big-Endian wie der Bus, mit ihren Vektoren (`conformance/sensor_vectors.json`, `generated/sensor_vectors.h`).
* **Selbstaktualisierung aus einem signierten Paket:** `self_update.py` ist der gesamte Ablauf für ein Programm, das sich aus einem GitHub-Release selbst aktualisiert, ohne eigenes Netzwerk und Fenster (der Aufrufer übergibt Download und Fortschritt): Es bietet nur eine strikt höhere Version mit Paket für die Plattform an, lädt nur von den Hosts der GitHub-Release-Downloads, prüft angekündigte Größe, SHA-256 und die Ed25519-Signatur von `urtc-pkg/1|App|Version|Plattform|sha256|Größe` gegen den im Programm fest hinterlegten Schlüssel, entpackt ohne je den Ordner zu verlassen (kein `..`, kein absoluter Pfad, kein Link, kein Gerät), verweigert die Installation, solange eine Operation auf dem Bus läuft, behält die zwei neuesten Releases, geht von selbst zurück, wenn der erste Start scheitert, und protokolliert jeden Schritt. Nur Standardbibliothek; kopiert mit `vendor_copy.py --set update`.
* **Das Menü „Nach Updates suchen“ der Programme, zum Zeichnen bereit:** `update_service.py` enthält die Optionen (alle vorsichtig: keine Prüfung, wenn die Person sie nicht verlangt, `auto_check` aus, `require_confirmation` an, keine Option, Prüfsumme oder Signatur zu überspringen oder einen Host hinzuzufügen; Einstellungen und `URTC_UPDATE_*`-Variablen, die Umgebung gewinnt und `lowering_warnings` meldet, wenn ein Lauf einen Schutz senkt), den angehefteten Ed25519-Schlüssel der Releases samt Kennung und die Schritte `check` / `prepare` / `install` / `rollback`; `update_controller.py` ist der Zustandsautomat, den ein Fenster zeichnet (Prüfen, verfügbar, Download, bereit, Installation, installiert, mit Fortschritt und kodiertem Fehler) und installiert erst nach `confirm_install`; `launcher.py` startet das Release, auf das `current.txt` zeigt, und kehrt zum vorherigen zurück, wenn ein Erststart scheitert; `tools/make_update_package.py` baut das reproduzierbare `.zip` / `.tar.gz` eines Releases mit `.sha256` und `.sig` und prüft es mit dem angehefteten Schlüssel. Kopiert mit `vendor_copy.py --set update`.
* **Werkzeuge:** `generate_constants.py` schreibt den C-Header, das TypeScript-Modul, das Python-Modul und die Tabelle (`--check` vergleicht), `make_conformance.py` schreibt die Vektoren (`--check`), `vendor_copy.py` kopiert Teile mit einer Sperrdatei in ein anderes Repository und prüft die Kopie, und `ci_validate.py` ist die gemeinsame Repository-Prüfung. `make_glance.py` von URTC-DOCS schreibt die Tabelle Auf einen Blick.
* **Installierbares Paket:** Jedes Release enthält ein signiertes Python-Wheel (`urtc-common`, nicht auf PyPI), ein signiertes Quellarchiv und die signierte generierte C-Header-Datei, reproduzierbar gebaut von `make_release_artifacts.py` (`build`, `verify`, `reproduce`, `smoke`); die Signatur ist die der Releases, der die Programme bereits vertrauen. Siehe [die Anleitung](docs/PACKAGE.md). `generate_canbus_doc.py` schreibt die Referenztabellen von `docs/CANBUS.TXT` im Firmware-Repository aus der Spezifikation (der Text darum bleibt unberührt, `--check` vergleicht).

- **Nachweisdatensätze und ihr Verlauf:** `evidence.py` schreibt und prüft die Datensätze (`urtc-evidence/1`, [docs/EVIDENCE.md](docs/EVIDENCE.md)); `evidence_history.py` listet die eines Ordners auf, die neuesten zuerst, jeden geprüft; `evidence_history_qt.py`, `qml/EvidenceHistoryDialog.qml` und `evidence_history_strings.py` (acht Sprachen) sind das Verlaufsfenster, das URTC-FLASHER, URTC-TESTER und URTC-UPDATER teilen (kopiert mit `vendor_copy.py --set history_qt` und `--set history_qml`).

- **Versionshinweise:** `tools/changelog_section.py VERSION [--heading] [--compat]` gibt den Abschnitt des CHANGELOG einer Version aus und, mit `--compat`, danach die Kompatibilitätstabelle aus `docs/COMPATIBILITY.md`; die Programme tragen eine Kopie (`vendor_copy.py --set release_notes`, mit `--set compat` für die Tabelle), damit der Text ihrer Version dieselbe Form hat.

## 🧩 Rolle in URTC

URTC-COMMON ist der Ort, an dem das CAN-Protokoll des Werkzeugkopfs einmal als Daten aufgeschrieben wird, damit die Firmware, URTC-FLASHER, URTC-TESTER und URTC-WEB-STUDIO nicht mehr vier getrennte Lesarten desselben Textes pflegen müssen. Es enthält die Spezifikation, das daraus Erzeugte, die Vektoren, die jede Implementierung reproduzieren muss, und die Transportschicht, die die beiden Python-Werkzeuge teilen. Für sich allein ändert es das Verhalten keines davon: Jedes Repository übernimmt es Schritt für Schritt (siehe docs/MIGRATION.md).

## 🏛️ Architektur

<p align="center">
  <img src="images/architecture.svg" alt="Architektur von URTC-COMMON: wer es nutzt, was es enthält und wovon es abhängt" width="100%">
</p>

Wie die Teile dieses Repositorys zusammenpassen: wer es nutzt, was es enthält und wovon es abhängt. Das Bild wird aus `docs/architecture.json` gezeichnet und gegen den Code geprüft.

<!-- urtc-section:screenshots -->
## 🖼️ Screenshots

Aufgenommen auf einem Prüfstand mit erfundenen Beispieldaten und ohne eine echte Anlage dahinter.

<p align="center">
  <img src="images/screenshots/conformance-and-describe.png" alt="Die Kommandozeile des Protokolls" width="100%">
</p>

<p align="center"><em>Die gemeinsamen Testvektoren gegen das Paket, und drei Kennungen Byte für Byte erklärt.</em></p>
<!-- /urtc-section:screenshots -->

## 🚀 Schnellstart

**Voraussetzungen:** Python 3.10 oder neuer; pytest und jsonschema für die Tests; Node 22.18 oder neuer, um das erzeugte TypeScript gegen die Vektoren auszuführen (optional)

```bash
python tools/generate_constants.py --check           # die C-, TypeScript- und Python-Dateien und die Tabelle sind aktuell
python tools/make_conformance.py --check             # die Vektoren sind aktuell
python -m urtc_common.cli conformance                # dieses Paket reproduziert jeden Vektor
python tools/vendor_copy.py check TARGET --source .  # eine Kopie in einem anderen Repository wurde nicht von Hand geändert und ist nicht veraltet
python -m pytest tests -q                            # die Unit-Tests und der Vergleich mit den Repositories neben diesem
python -m mypy                                       # die Typprüfung von urtc_common und urtc_ui
```

## 🧪 Tests

Die Suite hat 3969 Tests (`python -m pytest tests -q`). Sie prüfen die Spezifikation gegen ihr Schema, die erzeugten C-, TypeScript- und Python-Dateien gegen das, was die Generatoren schreiben, die Konformitätsvektoren in Python, in TypeScript mit Node und in C mit einem Host-Compiler, den SLCAN-Codec und die Transporte mit Attrappen, die virtuelle Platine, den signierten Selbstaktualisierungsablauf und den Vergleich mit den Repositories, die neben diesem geklont sind. Einige Tests werden übersprungen, wenn ein optionales Werkzeug (Node, ein C-Compiler, PySide6) oder ein Nachbar-Repository fehlt. `python -m mypy` prüft die Typen des Pakets.

### Betrieb und Werkzeuge

* **Erster Start eines aktualisierten Programms:** `python -m urtc_common.launcher ROOT [-- arguments]` startet die Version, auf die `current.txt` zeigt, und kehrt von selbst zur vorherigen zurück, wenn ein erster Start scheitert (er endet mit einem Fehler, bevor das Programm `mark_started` gemeldet hat). Wird `URTC_UPDATE_FIRST_START_MIN_S` auf eine Sekundenzahl über null gesetzt, gilt auch ein erster Start als gescheitert, der früher mit Code 0 endet; ohne Wert, mit 0 oder einem negativen Wert ändert sich nichts, ein Kommandozeilenprogramm, das absichtlich schnell endet, ist also nicht betroffen.

## 🏗️ Build und Veröffentlichung

`build.sh` / `build.bat` installieren das Paket und führen die Tests aus; `build-test.sh` / `build-test.bat` prüfen, ohne eine Version zu ändern; `run.sh` / `run.bat` starten die Befehlszeile (`conformance`, `describe`, `decode`, `slcan`). Jedes Release enthält ein signiertes Python-Wheel (`urtc-common`, nicht auf PyPI), ein signiertes Quellarchiv und den signierten erzeugten C-Header, reproduzierbar gebaut von `tools/make_release_artifacts.py` (`build`, `verify`, `reproduce`, `smoke`); siehe [die Paketanleitung](docs/PACKAGE.md).

## 📂 Struktur des Repositorys

<p align="center">
  <img src="images/repository-structure.svg" alt="Struktur des Repositorys URTC-COMMON" width="100%">
</p>

<details>
<summary>Textversion des Baums</summary>

```text
URTC-COMMON/
├── spec/                                            die Spezifikation, die Werkzeugprofile, die Versionen und der Textkatalog
├── src/urtc_common/                                 das Python-Paket: Protokoll, SLCAN, Transporte, virtuelle Platine, Selbstaktualisierung
├── tools/                                           Generatoren mit --check, vendor_copy.py und die gemeinsamen CI-Prüfungen
├── docs/                                            Verträge, Format, Migrationsleitfaden und erzeugte Tabellen
├── conformance/                                     die gemeinsamen Vektoren
├── generated/                                       C-Header, TypeScript-Modul und Vektor-Header
├── firmware_base/                                   C-Teile, die die Firmware-Repositorys teilen
├── qml/                                             Qt-Quick-Fenster, die die Programme teilen
├── tests/                                           Unit-Tests und der Vergleich mit den Nachbar-Repositorys
├── .github/                                         CI-Workflow sowie Vorlagen für Issues und Pull Requests
├── images/                                          Banner, Symbol, README-Bilder und Screenshots
├── build.sh build.bat                               Build-Skripte
├── build-test.sh build-test.bat                     Build- und Testskripte, die im Repository nichts ändern
├── test.sh test.bat                                 führen die Tests aus
├── run.sh run.bat                                   starten das Programm
├── urtc.project.json                                Manifest: Version, Rolle, Reifegrad und Build-Befehl
├── CHANGELOG.md                                     was sich in jeder Version geändert hat
├── SECURITY.md SUPPORT.md LICENSE                   Sicherheitsrichtlinie, Support und Lizenz
├── NOTICE                                           Lizenzen der enthaltenen Fremdteile
├── CONTRIBUTING.md CODE_OF_CONDUCT.md               wie man mitwirkt, und der Verhaltenskodex
├── .gitattributes .gitignore                        Git-Einstellungen
├── bump_version.py bump_manifest_version.py         Skripte, die die Version erhöhen
└── pyproject.toml requirements-dev.lock ruff.toml   Paket, festgelegte Werkzeuge und Lint-Einstellungen
```

</details>

## 🗺️ Roadmap und bekannte Grenzen

**Bekannte Grenzen heute**

* Nichts davon lief gegen eine Platine oder einen CAN-Adapter: Die Transporte werden mit Attrappen getestet, und die Spezifikation nennt für jeden Identifier, welche Implementierungen ihn definieren, sodass die Lücken sichtbar sind.
* Jedes Repository übernimmt nur die Teile, die es braucht, als gesperrte Kopien; was es nicht übernimmt, schreibt es weiterhin von Hand (siehe docs/MIGRATION.md).
* Die Tests, die die Spezifikation mit den anderen Repositories vergleichen, lesen deren Text, wenn sie neben diesem geklont sind, und werden sonst übersprungen.

**Als Nächstes**

* Jedes Repository Schritt für Schritt auf die Spezifikation umstellen ([Migrationsleitfaden](docs/MIGRATION.md)).

## 🌍 Sprachen

README und Texte gibt es auf Englisch, Spanisch, Französisch, Italienisch, Deutsch, Chinesisch, Japanisch und europäischem Portugiesisch.

## 🔗 Verwandte Projekte

URTC besteht aus unabhängigen Repositories mit jeweils eigener Version, eigenen Tests und eigenem README. Das ist die Familie, nach Gruppen:

* **URTC Tool Platform:**
  * [URTC](https://github.com/JuanenRac/URTC) - Firmware der Werkzeugkopf-Platine (25 Werkzeugprofile, CAN-Bootloader) und die Referenz des CAN-Protokolls.
  * **URTC-COMMON** (dieses Repository) - das CAN-Protokoll einmal als Daten geschrieben (Spezifikation, erzeugte Tabellen, Konformitätsvektoren) und der Code, den die Programme teilen.
  * [URTC-FLASHER](https://github.com/JuanenRac/URTC-FLASHER) - Desktop-Werkzeug, das die Platinen-Firmware über CAN oder über SWD/JTAG aktualisiert.
  * [URTC-GATEWAY](https://github.com/JuanenRac/URTC-GATEWAY) - Gateway vor dem CAN-Bus: lässt nur gelistete Kennungen durch, begrenzt ihre Rate und verlangt einen Sitzungsschlüssel.
  * [URTC-SMART-RACK](https://github.com/JuanenRac/URTC-SMART-RACK) - hardwareunabhängige C-Logik und Befehlsprotokoll für eine Werkzeugablage mit Vorheizen und Lebenszyklusverfolgung.
  * [URTC-TESTER](https://github.com/JuanenRac/URTC-TESTER) - Desktop-Live-Tester für den CAN-Bus, der die Bedienelemente und die Telemetrie des von einer Platine gemeldeten Werkzeugprofils zeigt.
  * [URTC-VISION-TOOL](https://github.com/JuanenRac/URTC-VISION-TOOL) - Sensor-Frame-Protokoll in C und ein Python-Thermo-/RGB-Begleiter für einen Inspektions-Werkzeugkopf.
  * [URTC-WEB-STUDIO](https://github.com/JuanenRac/URTC-WEB-STUDIO) - Browser-App, die die Platine über Web Serial und SLCAN flasht und testet, ohne Installation.
* **Ecosystem Operations:**
  * [URTC-DEVTOOLS](https://github.com/JuanenRac/URTC-DEVTOOLS) - die gemeinsamen Repository-Werkzeuge der Familie als versionierter Satz, mit einer Sperrdatei, die eine bearbeitete von einer veralteten Kopie unterscheidet.
  * [URTC-DOCS](https://github.com/JuanenRac/URTC-DOCS) - Architektur, Schnittstellen, Sicherheitsbasis und erzeugter Katalog des Ökosystems sowie die Werkzeuge, die alle Repositories vergleichen.
  * [URTC-UPDATER](https://github.com/JuanenRac/URTC-UPDATER) - Desktop-Werkzeug, das die Repositories der URTC-Familie erkennt, installiert und aktualisiert, jeweils eine ausdrückliche Aktion.

**Schwesterprojekte (unabhängig, mit derselben Basis und denselben Werkzeugen):**

* **[HYDRA-UMC-DOCS](https://github.com/JuanenRac/HYDRA-UMC-DOCS)** - Schwesterprojekt: das Dokumentationszentrum von HYDRA-UMC, einem unabhängigen Ökosystem, das Basis und Werkzeuge mit diesem teilt
* **[ARMOR-DOCS](https://github.com/JuanenRac/ARMOR-DOCS)** - Schwesterprojekt: das Dokumentationszentrum von A.R.M.O.R., dem Sicherheits-Ökosystem, ebenfalls unabhängig und auf derselben Basis
* **[JuanenRac](https://github.com/JuanenRac/JuanenRac)** - das Profil und das Status-Dashboard aller Ökosysteme

## 📚 Dokumentation

Wo man mehr liest:

* [Verträge: was jede Implementierung tun muss, und die bekannten Lücken](docs/CONTRACTS.md)
* [Spezifikationsformat und wie man es ändert](docs/SPEC_FORMAT.md)
* [Migration: wie jedes Repository sie übernimmt](docs/MIGRATION.md)
* [Protokolltabelle: jeder Identifier und wer ihn implementiert](docs/PROTOCOL_TABLE.md)
* [Mehrere Werkzeugköpfe an einem Bus](docs/MULTINODE.md)
* [Änderungsprotokoll dieses Repositories](CHANGELOG.md)
* [Lizenz (GPL-3.0-or-later)](LICENSE)
* Fragen, Ideen und Meldungen: electrohobby3d@gmail.com

## 🤝 Mitwirken und Community

* Führen Sie vor einem Pull Request `URTC_CI=1 python tools/ci_validate.py` aus: Es muss bestehen. Siehe [CONTRIBUTING.md](CONTRIBUTING.md) und den [Verhaltenskodex](CODE_OF_CONDUCT.md).
* Das README gibt es in acht Sprachen: Eine Textänderung wird in allen acht Dateien vorgenommen, und die mit anderen Repositories geteilten Abschnitte schreibt `tools/readme_sections.py` von URTC-COMMON.
* Beschreiben Sie nichts als auf einer Platine funktionierend, was nur gebaut wurde.
* Melden Sie eine Schwachstelle privat: [SECURITY.md](SECURITY.md). Fragen, Ideen und Meldungen: electrohobby3d@gmail.com ([SUPPORT.md](SUPPORT.md)).

## 👤 AUTOR

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 LIZENZ

GPL-3.0-or-later - siehe [LICENSE](LICENSE).
