"""The Web Launchpad's C export prints analog readings on the MicroPython scale."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

JS = (Path(__file__).resolve().parents[2] / "web" / "launchpad" / "js").as_uri()

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None or shutil.which("cc") is None, reason="node or a C compiler is not installed"
)


def run_js(source: str):
    """Run an ES module (@JS@ is web/launchpad/js) and return the JSON it prints."""
    result = subprocess.run(
        ["node", "--input-type=module", "-e", source.replace("@JS@", JS)],
        capture_output=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)

HAL = """#include <stdint.h>
#include <stdio.h>
typedef struct { int port; uint32_t clock_hz; int own_addr; } eos_i2c_config_t;
typedef struct { int channel, resolution_bits; uint32_t sample_rate_hz; } eos_adc_config_t;
static inline int eos_hal_init(void) { return 0; }
static inline int eos_i2c_init(const eos_i2c_config_t *c) { return c->port < 0; }
static inline int eos_adc_init(const eos_adc_config_t *c) { return c->channel < 0; }
static inline uint32_t eos_adc_read(uint8_t ch) { return ch == 0 ? 4095 : ch == 1 ? 2048 : 0; }
/* A full frame sent to a display: print which of its 8 lines have pixels. */
static inline int eos_i2c_write(uint8_t port, uint16_t addr, const uint8_t *b, size_t n)
{
    if (n != 1025) return 0;
    printf("display %d shows lines:", port);
    for (int row = 0; row < 8; row++)
        for (int i = 0; i < 128; i++) if (b[1 + row * 128 + i]) { printf(" %d", row); break; }
    printf("\\n");
    return addr == 0;
}
"""


def run_c(source: str, tmp: Path) -> str:
    """Compile an exported main.c against stand-in EoS headers and return what it prints."""
    (tmp / "eos").mkdir()
    (tmp / "eos" / "hal.h").write_text(HAL, encoding="utf-8")
    (tmp / "eos" / "hal_extended.h").write_text("", encoding="utf-8")
    (tmp / "main.c").write_text(source, encoding="utf-8")
    app = tmp / "app.exe"
    subprocess.run(["cc", "-std=c11", f"-I{tmp}", "-o", str(app), str(tmp / "main.c"), "-lm"], check=True, timeout=60)
    return subprocess.run([str(app)], capture_output=True, text=True, timeout=60, check=True).stdout


def test_reading_has_the_scale_of_read_u16(tmp_path: Path) -> None:
    source = run_js(
        """
import { makeBlock } from "@JS@/core.js";
import { generateEosC } from "@JS@/cgen.js";
import { Simulator } from "@JS@/sim.js";
const blocks = [makeBlock("print_analog", { pin: "GP26" }), makeBlock("print_analog", { pin: "GP27" })];
const { files, errors } = generateEosC(blocks, "pico", {});
console.log(JSON.stringify(errors.length ? errors : files["main.c"]));
"""
    )
    # The stand-in ADC reads 4095 (full scale) on channel 0 and 2048 on channel 1.
    assert run_c(source, tmp_path).split() == ["65535", "32775"]
