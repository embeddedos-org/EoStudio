// Project storage and edit history. Pure logic over an injected storage
// (localStorage in the page, a Map in tests); every read is validated.

import { fromEoStudio, toEoStudio } from "./core.js";

export const PROJECTS_KEY = "eostudio-launchpad:projects:v1";
export const LEGACY_KEY = "eostudio-launchpad:v1";
export const MAX_PROJECTS = 50;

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

// Reads the list, dropping anything that does not load; migrates the single
// project the first version kept.
export function listProjects(storage) {
  let raw = [];
  try {
    raw = JSON.parse(safeGet(storage, PROJECTS_KEY) || "[]");
  } catch {
    raw = [];
  }
  const out = [];
  for (const e of Array.isArray(raw) ? raw.slice(0, MAX_PROJECTS) : []) {
    if (!e || typeof e.id !== "string" || !/^p[a-z0-9]{1,30}$/.test(e.id)) continue;
    try {
      out.push({ id: e.id, project: fromEoStudio(e.data) });
    } catch {
      // a damaged entry is skipped, not allowed to break the list
    }
  }
  const legacy = safeGet(storage, LEGACY_KEY);
  if (legacy && !out.length) {
    try {
      out.push({ id: newId(), project: fromEoStudio(JSON.parse(legacy)) });
      writeAll(storage, out);
    } catch {
      // ignore an unreadable old entry
    }
  }
  return out.sort((a, b) => String(b.project.modified).localeCompare(String(a.project.modified)));
}

function writeAll(storage, list) {
  return safeSet(storage, PROJECTS_KEY, JSON.stringify(list.slice(0, MAX_PROJECTS).map(({ id, project }) => ({ id, data: toEoStudio(project) }))));
}

// Saves `project` under `id` (a new id if none); returns the id.
export function saveProject(storage, project, id = null) {
  const list = listProjects(storage).filter((e) => e.id !== id);
  const pid = id || newId();
  list.unshift({ id: pid, project });
  writeAll(storage, list);
  return pid;
}

export function deleteProject(storage, id) {
  writeAll(
    storage,
    listProjects(storage).filter((e) => e.id !== id),
  );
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
