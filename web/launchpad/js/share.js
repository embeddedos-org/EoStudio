// Share a project as a link. The project travels in the URL fragment
// (#project=...), which browsers never send to the server: sharing uploads
// nothing. Pure logic (no DOM), so it runs the same under `node --test`.
//
// Format: "v1." + base64url(deflate-raw(JSON of the .EoStudio file)).
// Opening a link goes through parseProjectFile, the same validation as
// opening a file, so a link can carry nothing a file could not.

import { LIMITS, parseProjectFile, toEoStudio } from "./core.js";

export const SHARE_PARAM = "project";
const PREFIX = "v1.";
// Links longer than this are unreliable in chat apps and some browsers;
// for such a project the user is told to export the .EoStudio file.
export const MAX_LINK_CHARS = 32 * 1024;

export class ShareError extends Error {
  constructor(message) {
    super(message);
    this.name = "ShareError";
  }
}

// "deflate-raw" came later than CompressionStream itself (Chrome 103,
// Safari 16.4, Firefox 113), so construct both to be sure.
export function shareSupported() {
  try {
    new CompressionStream("deflate-raw");
    new DecompressionStream("deflate-raw");
    return true;
  } catch {
    return false;
  }
}

function toBase64Url(bytes) {
  let bin = "";
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function fromBase64Url(text) {
  if (!/^[A-Za-z0-9_-]*$/.test(text)) throw new ShareError("the link is damaged (unexpected characters)");
  const b64 = text.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((text.length + 3) % 4);
  let bin;
  try {
    bin = atob(b64);
  } catch {
    throw new ShareError("the link is damaged");
  }
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i += 1) out[i] = bin.charCodeAt(i);
  return out;
}

async function pipeAll(bytes, stream, maxOut) {
  const writer = stream.writable.getWriter();
  // Errors surface through the reader; the writer's own promises are
  // observed so a damaged input cannot raise an unhandled rejection.
  writer.write(bytes).catch(() => {});
  writer.close().catch(() => {});
  const reader = stream.readable.getReader();
  const chunks = [];
  let size = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.length;
    // Stop as soon as the output passes the limit: a small link must not be
    // able to inflate into a huge project (a "zip bomb").
    if (size > maxOut) {
      await reader.cancel().catch(() => {});
      throw new ShareError("the project in the link is larger than 1 MB");
    }
    chunks.push(value);
  }
  const out = new Uint8Array(size);
  let at = 0;
  for (const c of chunks) {
    out.set(c, at);
    at += c.length;
  }
  return out;
}

/** The fragment payload for `project` ("v1.<data>"). Throws ShareError if too long. */
export async function encodeShare(project) {
  if (!shareSupported()) throw new ShareError("this browser cannot make share links");
  const json = new TextEncoder().encode(JSON.stringify(toEoStudio(project)));
  const packed = await pipeAll(json, new CompressionStream("deflate-raw"), Infinity);
  const payload = PREFIX + toBase64Url(packed);
  if (payload.length > MAX_LINK_CHARS) {
    throw new ShareError(`this project is too large for a link (${Math.ceil(payload.length / 1024)} KB); export the .EoStudio file instead`);
  }
  return payload;
}

/** The project in a fragment payload, validated like an opened file. */
export async function decodeShare(payload) {
  if (typeof payload !== "string" || !payload.startsWith(PREFIX)) throw new ShareError("this is not an EoStudio share link, or it is from a newer version");
  if (payload.length > MAX_LINK_CHARS * 2) throw new ShareError("the link is too long");
  if (!shareSupported()) throw new ShareError("this browser cannot open share links");
  let bytes;
  try {
    bytes = await pipeAll(fromBase64Url(payload.slice(PREFIX.length)), new DecompressionStream("deflate-raw"), LIMITS.maxImportBytes);
  } catch (err) {
    if (err instanceof ShareError) throw err;
    throw new ShareError("the link is damaged or incomplete");
  }
  let text;
  try {
    text = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch {
    throw new ShareError("the link is damaged");
  }
  try {
    return parseProjectFile(text);
  } catch (err) {
    throw new ShareError(err.message.replace(/^the file/, "the project in the link"));
  }
}

/** The share payload in a URL hash ("#project=v1...."), or null if there is none. */
export function payloadFromHash(hash) {
  if (typeof hash !== "string") return null;
  const m = /^#?project=(.*)$/s.exec(hash);
  return m ? m[1] : null;
}

/** A full link to `base` (the page's URL) carrying `payload`. */
export function shareUrl(base, payload) {
  const u = new URL(base);
  u.hash = `${SHARE_PARAM}=${payload}`;
  return u.href;
}
