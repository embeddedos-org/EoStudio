// Web Serial connection to a MicroPython board. Browser only (Chrome, Edge
// and other Chromium browsers on desktop; the page must be served over HTTPS
// or from localhost).

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export class BoardConnection {
  static supported() {
    return typeof navigator !== "undefined" && "serial" in navigator;
  }

  constructor({ onText, onState }) {
    this.onText = onText;
    this.onState = onState;
    this.port = null;
    this.reader = null;
    this.encoder = new TextEncoder();
    this.closing = false;
    this.handleDisconnect = (event) => {
      if (event.target === this.port) this.cleanup("The board was unplugged.");
    };
  }

  get connected() {
    return this.port !== null;
  }

  // `filters` comes from the board profile (its USB vendor ids), so the
  // picker lists only matching devices; an empty list shows every port. The
  // user chooses the port; the page cannot open one without that gesture.
  async connect(filters = []) {
    const port = await navigator.serial.requestPort(filters.length ? { filters } : {});
    await port.open({ baudRate: 115200 });
    this.port = port;
    this.closing = false;
    navigator.serial.addEventListener("disconnect", this.handleDisconnect);
    this.onState("connected");
    this.readLoop();
  }

  async readLoop() {
    const decoder = new TextDecoder();
    while (this.port && this.port.readable && !this.closing) {
      this.reader = this.port.readable.getReader();
      try {
        for (;;) {
          const { value, done } = await this.reader.read();
          if (done) break;
          if (value) this.onText(decoder.decode(value, { stream: true }));
        }
      } catch (err) {
        if (!this.closing) this.onText(`\n[serial error: ${err.message}]\n`);
      } finally {
        this.reader.releaseLock();
        this.reader = null;
      }
    }
  }

  // Writes in small pieces with a pause between them: the MicroPython raw
  // REPL reads into a small buffer and drops bytes sent faster than it
  // consumes them.
  async write(text, { chunk = 128, pause = 8 } = {}) {
    if (!this.port || !this.port.writable) throw new Error("No board is connected.");
    const bytes = this.encoder.encode(text);
    const writer = this.port.writable.getWriter();
    try {
      for (let i = 0; i < bytes.length; i += chunk) {
        await writer.write(bytes.slice(i, i + chunk));
        if (i + chunk < bytes.length) await sleep(pause);
      }
    } finally {
      writer.releaseLock();
    }
  }

  async disconnect() {
    this.closing = true;
    try {
      if (this.reader) await this.reader.cancel();
    } catch {
      // The reader is already closed.
    }
    await this.cleanup();
  }

  async cleanup(message) {
    const port = this.port;
    this.port = null;
    navigator.serial.removeEventListener("disconnect", this.handleDisconnect);
    if (port) {
      try {
        await port.close();
      } catch {
        // Closing an unplugged port throws; it is already gone.
      }
    }
    this.onState("disconnected", message);
  }
}

export { sleep };
