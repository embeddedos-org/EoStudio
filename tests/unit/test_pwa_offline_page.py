"""The generated service worker answers with the offline page when there is no network."""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from eostudio.platform.pwa_backend import PWAConfig, generate_service_worker

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")

# Runs the worker with stand-ins for the browser's cache and network: install
# it online, then ask for a page that is not cached while offline.
HARNESS = """
const source = process.argv[1];
const events = {};
const online = new Set(JSON.parse(process.argv[2]));
let offline = false;
const fetchPage = async (url) => {
  if (offline) throw new TypeError("Failed to fetch");
  return { url, status: online.has(url) ? 200 : 404, type: "basic", clone() { return this; } };
};
const stored = new Map();
const cache = {
  async add(url) { const r = await fetchPage(url); if (r.status !== 200) throw new TypeError("bad status"); stored.set(url, r); },
  addAll(urls) { return Promise.all(urls.map((u) => this.add(u))); },
  async put(request, response) { stored.set(request.url, response); },
};
const caches = { open: async () => cache, match: async (r) => stored.get(r.url ?? r), keys: async () => [] };
const self = { addEventListener: (type, fn) => (events[type] = fn), skipWaiting() {}, clients: { claim() {} } };
new Function("self", "caches", "fetch", source)(self, caches, (r) => fetchPage(r.url));
let installed;
events.install({ waitUntil: (p) => (installed = p) });
await installed;
offline = true;
let answer;
events.fetch({ request: { method: "GET", url: "/projects" }, respondWith: (p) => (answer = p) });
console.log(JSON.stringify((await answer)?.url ?? null));
"""
CORE = PWAConfig().precache_urls


def _offline_answer(config: PWAConfig, online: list):
    source = generate_service_worker(config)
    result = subprocess.run(
        ["node", "--input-type=module", "-e", HARNESS, source, json.dumps(online)],
        capture_output=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


@pytest.mark.parametrize("page", ["/offline.html", "/no-network.html"])
def test_offline_page_is_shown(page):
    assert _offline_answer(PWAConfig(offline_fallback=page), [*CORE, page]) == page


def test_site_without_an_offline_page_still_installs():
    assert _offline_answer(PWAConfig(), CORE) is None
