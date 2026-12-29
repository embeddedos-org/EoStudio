// Project storage and edit history. Pure logic over an injected storage
// (localStorage in the page, a Map in tests); every read is validated.

import { fromEoStudio, toEoStudio } from "./core.js";

export const PROJECTS_KEY = "eostudio-launchpad:projects:v1";
export const LEGACY_KEY = "eostudio-launchpad:v1";
export const MAX_PROJECTS = 50;
export const MIGRATED_KEY = "eostudio-launchpad:migrated:v1";
// Unreadable entries (from a newer version) are kept but do not count toward
// MAX_PROJECTS; this caps everything stored.
const MAX_STORED = MAX_PROJECTS * 2;

function readable(e) {
  try {
    fromEoStudio(e.data);
    return true;
  } catch {
    return false;
  }
}

function safeGet(storage, key) {
  try {
    return storage.getItem(key);
  } catch {
    return null;
  }
}

function safeSet(storage, key, value) {
  try {
    storage.setItem(key, value);
    return true;
  } catch {
    return false; // full, private window or blocked: the page still works
  }
}

const newId = () => `p${Date.now().toString(36)}${Math.random().toString(36).slice(2, 8)}`;

const ID = /^p[a-z0-9]{1,30}$/;

// Raw entries as stored. Entries this version cannot read (damaged, or from a
// newer version) are kept as they are, never dropped on the next write.
function readRaw(storage) {
  try {
    const raw = JSON.parse(safeGet(storage, PROJECTS_KEY) || "[]");
    return Array.isArray(raw) ? raw.filter((e) => e && typeof e.id === "string" && ID.test(e.id)) : [];
  } catch {
    return [];
  }
}

// The projects this version can open, newest first. Migrates (once) the
// single project the first version kept, then removes that old key.
export function listProjects(storage) {
  const raw = readRaw(storage);
  const out = [];
  for (const e of raw) {
    try {
      out.push({ id: e.id, project: fromEoStudio(e.data) });
    } catch {
      // shown nowhere, but kept in storage (see readRaw)
    }
  }
  // Migrate once: a marker stops a repeat even where the old key cannot be
  // removed, and a full list keeps the old key instead of growing past it.
  const legacy = safeGet(storage, LEGACY_KEY);
  if (legacy !== null && safeGet(storage, MIGRATED_KEY) === null && out.length < MAX_PROJECTS && raw.length < MAX_STORED) {
    try {
      const project = fromEoStudio(JSON.parse(legacy));
      const id = newId();
      raw.unshift({ id, data: toEoStudio(project) });
      if (safeSet(storage, PROJECTS_KEY, JSON.stringify(raw))) {
        out.push({ id, project });
        safeSet(storage, MIGRATED_KEY, "1");
        try {
          storage.removeItem(LEGACY_KEY);
        } catch {
          // the marker already prevents a second migration
        }
      }
    } catch {
      // an unreadable old entry is left alone
    }
  }
  return out.sort((a, b) => String(b.project.modified).localeCompare(String(a.project.modified)));
}

export class StoreFullError extends Error {
  constructor() {
    super(`This browser already keeps ${MAX_PROJECTS} projects. Delete or export some first.`);
    this.name = "StoreFullError";
  }
}

// Saves `project` under `id` (a new id if none) and returns the id. A new
// project is refused when the store is full: nothing is ever evicted.
export function saveProject(storage, project, id = null) {
  const raw = readRaw(storage);
  const entry = { id: id || newId(), data: toEoStudio(project) };
  const at = raw.findIndex((e) => e.id === entry.id);
  if (at === -1 && (raw.filter(readable).length >= MAX_PROJECTS || raw.length >= MAX_STORED)) throw new StoreFullError();
  if (at !== -1) raw.splice(at, 1);
  raw.unshift(entry);
  safeSet(storage, PROJECTS_KEY, JSON.stringify(raw));
  return entry.id;
}

export function deleteProject(storage, id) {
  safeSet(storage, PROJECTS_KEY, JSON.stringify(readRaw(storage).filter((e) => e.id !== id)));
}

export function duplicateProject(storage, id) {
  const e = listProjects(storage).find((x) => x.id === id);
  if (!e) return null;
  const copy = fromEoStudio(toEoStudio(e.project));
  copy.name = `${e.project.name} (copy)`.slice(0, 80);
  copy.modified = new Date().toISOString();
  return saveProject(storage, copy);
}

// Undo/redo over whole-project snapshots (the .EoStudio form, so a restored
// state goes through the same validation as an opened file).
export class History {
  constructor(limit = 100) {
    this.limit = limit;
    this.past = [];
    this.future = [];
  }

  // Record the state *before* a change.
  push(project) {
    const snap = JSON.stringify(toEoStudio(project));
    // A new change always ends the redo branch, even when the state before
    // it equals the last snapshot.
    this.future = [];
    if (this.past[this.past.length - 1] === snap) return;
    this.past.push(snap);
    if (this.past.length > this.limit) this.past.shift();
  }

  // Record a snapshot string taken earlier (the page keeps the last saved
  // state, so the snapshot is from before the change).
  record(snap) {
    this.future = [];
    if (!snap || this.past[this.past.length - 1] === snap) return;
    this.past.push(snap);
    if (this.past.length > this.limit) this.past.shift();
  }

  canUndo() {
    return this.past.length > 0;
  }

  canRedo() {
    return this.future.length > 0;
  }

  undo(current) {
    if (!this.past.length) return null;
    this.future.push(JSON.stringify(toEoStudio(current)));
    return fromEoStudio(JSON.parse(this.past.pop()));
  }

  redo(current) {
    if (!this.future.length) return null;
    this.past.push(JSON.stringify(toEoStudio(current)));
    return fromEoStudio(JSON.parse(this.future.pop()));
  }

  clear() {
    this.past = [];
    this.future = [];
  }
}
