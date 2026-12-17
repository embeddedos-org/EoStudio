// Run with: node --test web/launchpad/test/store.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";

import { makeBlock, newProject, toEoStudio } from "../js/core.js";
import { History, LEGACY_KEY, PROJECTS_KEY, deleteProject, duplicateProject, listProjects, saveProject } from "../js/store.js";
import { tokenize } from "../js/pyhl.js";

class MemStorage {
  constructor() {
    this.m = new Map();
  }
  getItem(k) {
    return this.m.has(k) ? this.m.get(k) : null;
  }
  setItem(k, v) {
    this.m.set(k, String(v));
  }
}

const proj = (name, t) => {
  const p = newProject({ name, blocks: [makeBlock("wait")] });
  p.modified = t;
  return p;
};

test("projects: save, list newest first, duplicate, delete", () => {
  const s = new MemStorage();
  const a = saveProject(s, proj("A", "2026-01-01T00:00:00Z"));
  const b = saveProject(s, proj("B", "2026-02-01T00:00:00Z"));
  assert.deepEqual(listProjects(s).map((e) => e.project.name), ["B", "A"]);
  const c = duplicateProject(s, a);
  assert.ok(c && c !== a);
  assert.ok(listProjects(s).some((e) => e.project.name === "A (copy)"));
  deleteProject(s, b);
  assert.equal(listProjects(s).some((e) => e.id === b), false);
  // Saving under an existing id replaces it.
  saveProject(s, proj("A2", "2026-03-01T00:00:00Z"), a);
  assert.equal(listProjects(s).filter((e) => e.id === a)[0].project.name, "A2");
});

test("projects: damaged or hostile entries are skipped; the old single project migrates", () => {
  const s = new MemStorage();
  s.setItem(PROJECTS_KEY, JSON.stringify([{ id: "bad id", data: {} }, { id: "pok", data: { nope: 1 } }, "x"]));
  assert.deepEqual(listProjects(s), []);
  s.setItem(PROJECTS_KEY, "{not json");
  s.setItem(LEGACY_KEY, JSON.stringify(toEoStudio(proj("Old", "2026-01-01T00:00:00Z"))));
  assert.deepEqual(listProjects(s).map((e) => e.project.name), ["Old"]);
  assert.match(s.getItem(PROJECTS_KEY), /"Old"/, "migrated into the list");
});

test("projects: storage that throws does not break the page", () => {
  const broken = {
    getItem() {
      throw new Error("blocked");
    },
    setItem() {
      throw new Error("blocked");
    },
  };
  assert.deepEqual(listProjects(broken), []);
  assert.ok(saveProject(broken, proj("X", "2026-01-01T00:00:00Z")));
});

test("history: undo and redo restore whole-project snapshots", () => {
  const h = new History(3);
  let p = proj("P", "2026-01-01T00:00:00Z");
  h.push(p);
  p = { ...p, name: "P1" };
  h.push(p);
  p = { ...p, name: "P2" };
  assert.equal(h.undo(p).name, "P1");
  const back = h.undo({ ...p, name: "P1" });
  assert.equal(back.name, "P");
  assert.equal(h.canUndo(), false);
  assert.equal(h.redo(back).name, "P1");
  // A new change clears the redo stack; the limit drops the oldest state.
  h.push(back);
  assert.equal(h.canRedo(), false);
  for (const n of ["a", "b", "c", "d"]) h.push({ ...back, name: n });
  assert.equal(h.past.length, 3);
});

test("pyhl: tokens cover the source exactly and classify Python", () => {
  const src = 'def f(x):\n    # note\n    return "s\\"q" + 0x1F + 3.5e2  # end\nprint(f(True))\n';
  const toks = tokenize(src);
  assert.equal(toks.map((t) => t[1]).join(""), src, "no text lost or added");
  const kinds = (k) => toks.filter((t) => t[0] === k).map((t) => t[1]);
  assert.deepEqual(kinds("keyword"), ["def", "return", "True"]);
  assert.deepEqual(kinds("def"), ["f"]);
  assert.deepEqual(kinds("string"), ['"s\\"q"']);
  assert.deepEqual(kinds("number"), ["0x1F", "3.5e2"]);
  assert.deepEqual(kinds("comment"), ["# note", "# end"]);
  assert.deepEqual(kinds("builtin"), ["print"]);
  // Unterminated strings and odd characters still cover the text.
  for (const s of ['"open', "'''x", "a = é ~ $"]) assert.equal(tokenize(s).map((t) => t[1]).join(""), s);
});
