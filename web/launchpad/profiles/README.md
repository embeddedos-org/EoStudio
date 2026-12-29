# Board profiles

A board profile describes a MicroPython board as data, so the launchpad can
design for it, check pins, generate code, draw it in 3D and connect to it.
The built-in profiles (Raspberry Pi Pico, Pico W, Pico 2, Pico 2 W, ESP32
DevKitC) live in `js/hw.js`. Anyone can add another board: write a profile file
and choose **Add any MicroPython board** on the launch screen. The file is read
in the browser only; nothing is uploaded.

`example-board.json` is a complete, valid example.

## Fields

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | `a-z`, `0-9`, `_`; must not be a built-in id |
| `name` | yes | Shown in the board list and the editor |
| `chip` | no | Shown on the board card and printed on the 3D chip |
| `runtime` | yes | Must be `"micropython"` |
| `pins` | yes | Pin name → `{ "id": <Pin() argument>, "caps": [...] }`; 1–80 pins |
| `led` | no | Name of the on-board LED pin (must have `out`) |
| `avoid` | no | Pins automatic pin choice leaves till last (for example boot-strapping pins) |
| `usb` | no | `[{ "usbVendorId": <number> }]`, filters the browser's port picker |
| `firmware.url` | no | An `https://` page to download MicroPython for the board |
| `firmware.steps` | no | Up to 8 setup steps shown in **Set up board** |
| `layout.style` | no | `"pico"` (castellated pads) or `"module"` (radio module on headers) |
| `layout.width`, `layout.length` | no | Board size in mm, 10–120 |
| `layout.left`, `layout.right` | no | Pin names along each long edge, from the USB end |

### Pin capabilities

| Cap | The pin can… | Used by |
| --- | --- | --- |
| `in` | be read as a digital input | buttons, PIR, digital inputs, ultrasonic echo |
| `out` | drive a digital output | LEDs, relays, motor direction, ultrasonic trigger |
| `pwm` | output PWM | dimmed LEDs, buzzers, servos, motor speed |
| `adc` | read analog values with `ADC(Pin(id))` | potentiometers, light and temperature sensors |

A pin with an empty `caps` list (power, ground, reserved) is drawn but never
offered. `id` is what the generated code passes to `Pin()`: a GPIO number, or a
name the board's MicroPython port accepts (such as `"LED"`).

Take capabilities from the board's data sheet and its MicroPython port
documentation. The launchpad checks every design against them: a part on a
pin that cannot do what it needs, or two parts on one pin, is reported before
anything runs.
