// Run with: node --test web/launchpad/test/share.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";

import { makeBlock, newProject, toEoStudio } from "../js/core.js";
import { MAX_LINK_CHARS, ShareError, decodeShare, encodeShare, payloadFromHash, shareSupported, shareUrl } from "../js/share.js";

const deflate = async (bytes) => new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new CompressionStream("deflate-raw"))).arrayBuffer());
const b64url = (bytes) => Buffer.from(bytes).toString("base64").replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

test("share: a project round-trips through a link", async () => {
  const p = newProject({ name: "Blink ünïcode ✓", board: "pico", blocks: [makeBlock("wait")] });
  const payload = await encodeShare(p);
  assert.match(payload, /^v1\.[A-Za-z0-9_-]+$/, "URL-safe, no padding");
  const back = await decodeShare(payload);
  assert.deepEqual(toEoStudio(back), toEoStudio(p));
});

test("share: the link lives in the fragment and keeps the page's path", () => {
  const url = shareUrl("https://www.embeddedos.org/eostudio/lab/?x=1#old", "v1.abc");
  assert.equal(url, "https://www.embeddedos.org/eostudio/lab/?x=1#project=v1.abc");
  assert.equal(payloadFromHash(new URL(url).hash), "v1.abc");
  assert.equal(payloadFromHash("#something-else"), null);
  assert.equal(payloadFromHash(""), null);
});

test("share: damaged, foreign or truncated links are refused with a clear error", async () => {
  const good = await encodeShare(newProject({ name: "P", blocks: [makeBlock("wait")] }));
  for (const bad of ["", "v2.abc", "v1.not*base64", "v1." + "A".repeat(10), good.slice(0, Math.floor(good.length / 2))]) {
    await assert.rejects(decodeShare(bad), ShareError, `refused: ${bad.slice(0, 20)}`);
  }
});

test("share: a small link cannot inflate past the 1 MB import limit", async () => {
  const bomb = await deflate(new TextEncoder().encode(" ".repeat(3 * 1024 * 1024)));
  const payload = `v1.${b64url(bomb)}`;
  assert.ok(payload.length < 8 * 1024, "the bomb itself is small");
  await assert.rejects(decodeShare(payload), /larger than 1 MB/);
});

test("share: a link's content goes through the same validation as a file", async () => {
  const hostile = new TextEncoder().encode(JSON.stringify({ format_version: 1, nope: "<script>" }));
  await assert.rejects(decodeShare(`v1.${b64url(await deflate(hostile))}`), ShareError);
  const notJson = new TextEncoder().encode("{not json");
  await assert.rejects(decodeShare(`v1.${b64url(await deflate(notJson))}`), /not valid JSON/);
});

test("share: a project too large for a link says to export the file", async () => {
  // Random text does not compress, so this project's link is over the limit.
  const noise = Array.from({ length: 60000 }, () => String.fromCharCode(33 + Math.floor(Math.random() * 90))).join("");
  const p = newProject({ name: "Big", blocks: [makeBlock("wait")] });
  p.mode = "code";
  p.code = noise;
  await assert.rejects(encodeShare(p), (err) => err instanceof ShareError && /export the \.EoStudio file/.test(err.message));
  assert.ok(MAX_LINK_CHARS >= 16 * 1024);
});

test("share: browsers without deflate-raw are told so, not that the link is damaged", async () => {
  const real = [globalThis.CompressionStream, globalThis.DecompressionStream];
  class Old {
    constructor(format) {
      if (format !== "gzip" && format !== "deflate") throw new TypeError("Unsupported");
    }
  }
  try {
    globalThis.CompressionStream = Old;
    globalThis.DecompressionStream = Old;
    assert.equal(shareSupported(), false);
    await assert.rejects(decodeShare("v1.AAAA"), /cannot open share links/);
    await assert.rejects(encodeShare(newProject({ name: "P", blocks: [makeBlock("wait")] })), /cannot make share links/);
  } finally {
    [globalThis.CompressionStream, globalThis.DecompressionStream] = real;
  }
  assert.equal(shareSupported(), true);
});
