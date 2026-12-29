three.module.min.js: three@0.160.0 build/three.module.min.js from the npm registry (MIT, see three.LICENSE).
sha256 3e690ac7d180b0aadf0891bea39eec643e29e2d3e75c99b18689518665f69ba6
Vendored so the launchpad loads nothing from another host; refresh by replacing the file and this record.
rp2040js/: rp2040js 1.4.2 (MIT, see rp2040js/LICENSE), dist/esm from the npm registry,
without gdb/gdb-tcp-server.js (Node only). https://github.com/wokwi/rp2040js
micropython/: official MicroPython v1.24.1 firmware for the Raspberry Pi Pico (MIT, see micropython/README.txt).
micropython-lib.LICENSE: MIT licence of micropython-lib (the SSD1306 driver in js/drivers/ssd1306.js).
rp2040-bootrom.js (not in the repository): the RP2040 B1 boot ROM the chip emulator needs. It contains
Mark Owen's floating-point library, licensed for use "solely on a Raspberry Pi RP2040 device" or under
GPLv2 from its author, so it is not published until that is decided. Without it the launchpad works and
simply does not offer the emulated chip; the emulator test skips.
