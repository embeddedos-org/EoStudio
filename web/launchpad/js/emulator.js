// Chip-level emulation: an emulated RP2040 (rp2040js) running the official
// MicroPython firmware, in the page. It has the same interface as the Web
// Serial BoardConnection (connect / write / disconnect, onText / onState), so
// Run, Stop and the raw REPL work unchanged, and the real MicroPython runs
// the generated program or hand-written Python.
//
// The parts around the chip are emulated where the chip sees them:
//   - outputs: each GPIO's level, duty cycle and frequency are measured in
//     emulated time (LEDs, PWM, servo pulses, buzzer tones, motor speed);
//   - inputs: GPIO levels and ADC samples are set on the chip;
//   - ultrasonic ranger: an echo pulse timed in emulated nanoseconds;
//   - I2C: an SSD1306 OLED (framebuffer) and an MPU-6050 IMU (registers);
//   - NeoPixel: WS2812 bits decoded from the data pin's pulse widths.
//
// Limits: RP2040 only (rp2040js does not emulate the RP2350 or the ESP32);
// the emulated flash has no writable file system, so "Save to board" is a
// real-board feature.

const FLASH_START = 0x10000000;
const UF2_MAGIC = 0x0a324655;
const HIGH = 1; // GPIOPinState.High

// Copies a UF2 image into flash. Exported for tests.
export function loadUf2(mcu, bytes) {
  let blocks = 0;
  for (let off = 0; off + 512 <= bytes.length; off += 512) {
    const dv = new DataView(bytes.buffer, bytes.byteOffset + off, 512);
    if (dv.getUint32(0, true) !== UF2_MAGIC) continue;
    const addr = dv.getUint32(12, true);
    const size = dv.getUint32(16, true);
    if (size > 476 || addr < FLASH_START) throw new Error("the firmware image is not a valid RP2040 UF2 file");
    mcu.flash.set(bytes.subarray(off + 32, off + 32 + size), addr - FLASH_START);
    blocks += 1;
  }
  if (!blocks) throw new Error("the firmware image has no UF2 blocks");
  return blocks;
}

// --- Emulated I2C devices ------------------------------------------------------------

// SSD1306: command bytes (control 0x00/0x80) set the column and page window;
// data bytes (control 0x40) fill a 128x64 framebuffer in horizontal mode.
export class Ssd1306Device {
  constructor(onFrame) {
    this.fb = new Uint8Array(1024);
    this.onFrame = onFrame;
    this.ctrl = null;
    this.pending = null; // [command, args...]
    this.col = [0, 127];
    this.page = [0, 7];
    this.x = 0;
    this.y = 0;
    this.dirty = false;
  }

  start() {
    this.ctrl = null;
  }

  write(byte) {
    if (this.ctrl === null) {
      this.ctrl = byte;
      return;
    }
    if (this.ctrl & 0x40) this.data(byte);
    else this.command(byte);
  }

  command(byte) {
    const ARGS = { 0x20: 1, 0x21: 2, 0x22: 2, 0x81: 1, 0x8d: 1, 0xa8: 1, 0xad: 1, 0xd3: 1, 0xd5: 1, 0xd9: 1, 0xda: 1, 0xdb: 1 };
    if (this.pending) {
      this.pending.push(byte);
      if (this.pending.length - 1 < ARGS[this.pending[0]]) return;
      const [cmd, a, b] = this.pending;
      this.pending = null;
      if (cmd === 0x21) {
        this.col = [a & 127, b & 127];
        this.x = this.col[0];
      }
      if (cmd === 0x22) {
        this.page = [a & 7, b & 7];
        this.y = this.page[0];
      }
      return;
    }
    if (ARGS[byte]) this.pending = [byte];
  }

  data(byte) {
    this.fb[this.y * 128 + this.x] = byte;
    this.dirty = true;
    this.x += 1;
    if (this.x > this.col[1]) {
      this.x = this.col[0];
      this.y = this.y >= this.page[1] ? this.page[0] : this.y + 1;
    }
  }

  stop() {
    if (this.dirty) {
      this.dirty = false;
      this.onFrame(this.fb.slice());
    }
  }
}

// MPU-6050: register file; the accelerometer follows the tilt the page sets
// (pitch and roll in degrees), the gyroscope reads still.
export class Mpu6050Device {
  constructor(getTilt) {
    this.regs = new Uint8Array(128);
    this.regs[0x75] = 0x68; // WHO_AM_I
    this.getTilt = getTilt;
    this.ptr = 0;
    this.first = true;
  }

  start() {
    this.first = true;
    const { pitch = 0, roll = 0 } = this.getTilt() || {};
    const rad = Math.PI / 180;
    const ax = -Math.sin(pitch * rad);
    const ay = Math.sin(roll * rad) * Math.cos(pitch * rad);
    const az = Math.cos(roll * rad) * Math.cos(pitch * rad);
    const put = (reg, v) => {
      const raw = Math.max(-32768, Math.min(32767, Math.round(v))) & 0xffff;
      this.regs[reg] = raw >> 8;
      this.regs[reg + 1] = raw & 0xff;
    };
    put(0x3b, ax * 16384);
    put(0x3d, ay * 16384);
    put(0x3f, az * 16384);
    put(0x43, 0);
    put(0x45, 0);
    put(0x47, 0);
  }

  write(byte) {
    if (this.first) this.ptr = byte & 127;
    else this.regs[this.ptr++ & 127] = byte;
    this.first = false;
  }

  read() {
    return this.regs[this.ptr++ & 127];
  }

  stop() {}
}

// WS2812 decoder: a 1 bit is a ~0.7 us high pulse, a 0 bit ~0.35 us; a low
// gap over 50 us latches the frame. Bytes arrive as G, R, B per pixel.
export class Ws2812Decoder {
  constructor(count, onFrame) {
    this.count = count;
    this.onFrame = onFrame;
    this.bits = [];
    this.riseAt = null;
    this.fallAt = null;
  }

  edge(high, nanos) {
    if (high) {
      if (this.fallAt !== null && nanos - this.fallAt > 50000) this.latch();
      this.riseAt = nanos;
    } else if (this.riseAt !== null) {
      this.bits.push(nanos - this.riseAt > 550 ? 1 : 0);
      this.fallAt = nanos;
      this.riseAt = null;
    }
  }

  // Called on a timer too, so the last frame shows without a next edge.
  idle(nanos) {
    if (this.bits.length && this.fallAt !== null && nanos - this.fallAt > 50000) this.latch();
  }

  latch() {
    const bytes = [];
    for (let i = 0; i + 8 <= this.bits.length; i += 8) bytes.push(this.bits.slice(i, i + 8).reduce((v, b) => (v << 1) | b, 0));
    this.bits = [];
    if (bytes.length < 3) return;
    const colors = [];
    for (let p = 0; p < this.count; p += 1) {
      const [g = 0, r = 0, b = 0] = bytes.slice(p * 3, p * 3 + 3);
      colors.push([r, g, b]);
    }
    this.onFrame(colors);
  }
}

// --- The emulated board ----------------------------------------------------------------

export class EmulatedBoard {
  static supported(profile) {
    return profile?.emulator?.chip === "rp2040";
  }

  /**
   * @param {object} o
   * @param {(text:string)=>void} o.onText    serial output
   * @param {(state:string, message?:string)=>void} o.onState
   * @param {(pins:Map<number,{level:number,duty:number,freq:number}>)=>void} [o.onPins]  every ~100 ms
   * @param {()=>Promise<{rp2040js:object, bootromB1:Uint32Array, firmware:Uint8Array}>} [o.load]
   */
  constructor({ onText, onState, onPins = () => {}, load = defaultLoad }) {
    this.onText = onText;
    this.onState = onState;
    this.onPins = onPins;
    this.load = load;
    this.sim = null;
    this.cdc = null;
    this.pins = new Map();
    this.i2c = [new Map(), new Map()];
    this.decoders = new Map();
    this.echo = null;
    this.timer = 0;
    this.encoder = new TextEncoder();
    this.decoder = new TextDecoder();
  }

  get connected() {
    return this.sim !== null;
  }

  get nanos() {
    return this.sim ? this.sim.clock.nanos : 0;
  }

  async connect() {
    const { rp2040js, bootromB1, firmware } = await this.load();
    const { Simulator, USBCDC, ConsoleLogger, LogLevel } = rp2040js;
    const sim = new Simulator();
    const mcu = sim.rp2040;
    mcu.loadBootrom(bootromB1);
    mcu.logger = new ConsoleLogger(LogLevel.Error);
    loadUf2(mcu, firmware);
    this.mcu = mcu;

    // Pin activity, measured in emulated time.
    // Duty and frequency are measured over whole periods (rising edge to
    // rising edge), so a window that cuts a PWM period does not skew them.
    for (let g = 0; g < 30; g += 1) {
      const st = { level: 0, since: 0, high: 0, rises: 0, firstRise: null, firstHigh: 0, lastRise: null, lastHigh: 0 };
      this.pins.set(g, st);
      mcu.gpio[g].addListener((state) => {
        const now = sim.clock.nanos;
        const level = state === HIGH ? 1 : 0;
        if (level === st.level) return;
        if (st.level) st.high += now - st.since;
        else {
          st.rises += 1;
          if (st.firstRise === null) {
            st.firstRise = now;
            st.firstHigh = st.high;
          }
          st.lastRise = now;
          st.lastHigh = st.high;
        }
        st.level = level;
        st.since = now;
        this.decoders.get(g)?.edge(level === 1, now);
        if (this.echo && g === this.echo.trigger && !level) this.fireEcho();
      });
    }
    // I2C devices on both controllers.
    mcu.i2c.forEach((bus, n) => {
      let dev = null;
      bus.onStart = () => bus.completeStart();
      bus.onConnect = (addr) => {
        dev = this.i2c[n].get(addr) ?? null;
        dev?.start();
        bus.completeConnect(Boolean(dev));
      };
      bus.onWriteByte = (v) => {
        dev?.write(v);
        bus.completeWrite(Boolean(dev));
      };
      bus.onReadByte = () => bus.completeRead(dev?.read ? dev.read() : 0xff);
      bus.onStop = () => {
        dev?.stop();
        dev = null;
        bus.completeStop();
      };
    });

    const cdc = new USBCDC(mcu.usbCtrl);
    cdc.onDeviceConnected = () => {
      cdc.sendSerialByte(13);
      cdc.sendSerialByte(10);
    };
    cdc.onSerialData = (bytes) => this.onText(this.decoder.decode(bytes, { stream: true }));
    this.cdc = cdc;
    mcu.core.PC = FLASH_START;
    sim.execute();
    this.sim = sim;
    this.timer = setInterval(() => this.report(), 100);
    this.onState("connected");
  }

  report() {
    if (!this.sim) return;
    const now = this.sim.clock.nanos;
    const out = new Map();
    for (const [g, st] of this.pins) {
      const span = st.lastRise - st.firstRise;
      if (st.rises >= 2 && span > 0) {
        out.set(g, { level: st.level, duty: Math.min(1, (st.lastHigh - st.firstHigh) / span), freq: (st.rises - 1) / (span / 1e9) });
        // The next window starts at the last whole period's edge.
        st.firstRise = st.lastRise;
        st.firstHigh = st.lastHigh;
        st.rises = 1;
      } else {
        out.set(g, { level: st.level, duty: st.level, freq: 0 });
        // No complete period: a steady pin; restart the count from here.
        if (now - (st.lastRise ?? 0) > 1e8) {
          st.rises = 0;
          st.firstRise = null;
        }
      }
    }
    for (const d of this.decoders.values()) d.idle(now);
    this.onPins(out);
  }

  // The MicroPython raw REPL reads USB data into a small buffer: send in
  // pieces with a pause, as for a real board.
  async write(text, { chunk = 64, pause = 4 } = {}) {
    if (!this.cdc) throw new Error("The emulated board is not running.");
    const bytes = this.encoder.encode(text);
    for (let i = 0; i < bytes.length; i += chunk) {
      for (const b of bytes.subarray(i, i + chunk)) this.cdc.sendSerialByte(b);
      if (i + chunk < bytes.length) await new Promise((r) => setTimeout(r, pause));
    }
  }

  async disconnect() {
    clearInterval(this.timer);
    this.sim?.stop();
    this.sim = null;
    this.cdc = null;
    this.onState("disconnected");
  }

  // --- Inputs ---------------------------------------------------------------------
  setPin(gpio, high) {
    this.mcu?.gpio[gpio]?.setInputValue(Boolean(high));
  }

  // value: 0..4095 (12-bit)
  setAdc(channel, value) {
    if (this.mcu) this.mcu.adc.channelValues[channel] = Math.max(0, Math.min(4095, Math.round(value)));
  }

  addI2cDevice(bus, addr, device) {
    this.i2c[bus]?.set(addr, device);
  }

  clearDevices() {
    this.i2c.forEach((m) => m.clear());
    this.decoders.clear();
    this.echo = null;
  }

  addNeoPixel(gpio, count, onFrame) {
    this.decoders.set(gpio, new Ws2812Decoder(count, onFrame));
  }

  // Ultrasonic ranger: after the trigger pulse ends, the echo pin goes high
  // for the sound's round trip (58.3 us per cm).
  setRanger(trigger, echo, getCm) {
    this.echo = { trigger, echo, getCm };
  }

  fireEcho() {
    const { echo, getCm } = this.echo;
    const clock = this.sim.clock;
    const width = Math.max(1, getCm()) * 58300; // ns
    const up = clock.createAlarm(() => {
      this.setPin(echo, true);
      const down = clock.createAlarm(() => this.setPin(echo, false));
      down.schedule(width);
    });
    up.schedule(20000);
  }
}

// Browser loader: vendored modules and firmware, same origin only.
async function defaultLoad() {
  const [rp2040js, rom, fw] = await Promise.all([
    import("../vendor/rp2040js/index.js"),
    import("../vendor/rp2040-bootrom.js"),
    fetch(new URL("../vendor/micropython/RPI_PICO-v1.24.1.uf2", import.meta.url)).then((r) => {
      if (!r.ok) throw new Error(`could not load the MicroPython firmware (HTTP ${r.status})`);
      return r.arrayBuffer();
    }),
  ]);
  return { rp2040js, bootromB1: rom.bootromB1, firmware: new Uint8Array(fw) };
}
