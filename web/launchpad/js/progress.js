// Missions, XP, ranks and badges. Pure logic (no DOM, no storage) so it is
// tested under `node --test`; app.js stores the progress object.

export const RANKS = Object.freeze([
  { xp: 0, name: "Cadet" },
  { xp: 100, name: "Maker" },
  { xp: 250, name: "Builder" },
  { xp: 450, name: "Engineer" },
  { xp: 700, name: "Architect" },
]);

export const XP_PER_OBJECTIVE = 25;
export const XP_MISSION_BONUS = 50;

export function rankFor(xp) {
  let index = 0;
  for (let i = 0; i < RANKS.length; i += 1) if (xp >= RANKS[i].xp) index = i;
  const rank = RANKS[index];
  const next = RANKS[index + 1] ?? null;
  const span = next ? next.xp - rank.xp : 1;
  const into = next ? xp - rank.xp : 1;
  return { index, name: rank.name, next, progress: Math.max(0, Math.min(1, into / span)) };
}

export function emptyProgress() {
  return { xp: 0, missions: {} };
}

// Reads progress from untrusted storage; anything unexpected becomes empty.
export function cleanProgress(raw, missions) {
  const out = emptyProgress();
  if (!raw || typeof raw !== "object") return out;
  const known = new Map(missions.map((m) => [m.id, new Set(m.objectives.map((o) => o.id))]));
  if (raw.missions && typeof raw.missions === "object") {
    for (const [id, entry] of Object.entries(raw.missions)) {
      const objectives = known.get(id);
      if (!objectives || !entry || !Array.isArray(entry.done)) continue;
      const done = [...new Set(entry.done.filter((d) => objectives.has(d)))];
      out.missions[id] = { done, complete: done.length === objectives.size };
    }
  }
  // XP is recomputed from what is done, so a hand-edited number cannot stick.
  out.xp = totalXp(out, missions);
  return out;
}

export function totalXp(progress, missions) {
  let xp = 0;
  for (const m of missions) {
    const entry = progress.missions[m.id];
    if (!entry) continue;
    xp += entry.done.length * XP_PER_OBJECTIVE;
    if (entry.complete) xp += XP_MISSION_BONUS;
  }
  return xp;
}

// Which objectives a project currently satisfies. `events` is the set of
// things that happened while it was open: connected, ran, saved, exported.
export function evaluate(mission, project, events) {
  const ctx = { project, events, blocks: flatten(project.blocks) };
  return mission.objectives.filter((o) => o.check(ctx)).map((o) => o.id);
}

// Records newly met objectives. Returns the new progress plus what changed,
// for the toast and the celebration. Objectives never un-complete.
export function record(progress, missions, missionId, metIds) {
  const mission = missions.find((m) => m.id === missionId);
  if (!mission) return { progress, gained: 0, newly: [], completed: false };
  const prev = progress.missions[missionId] ?? { done: [], complete: false };
  const newly = metIds.filter((id) => !prev.done.includes(id));
  if (newly.length === 0) return { progress, gained: 0, newly: [], completed: false };
  const done = [...prev.done, ...newly];
  const complete = done.length === mission.objectives.length;
  const next = {
    ...progress,
    missions: { ...progress.missions, [missionId]: { done, complete } },
  };
  next.xp = totalXp(next, missions);
  return {
    progress: next,
    gained: next.xp - progress.xp,
    newly,
    completed: complete && !prev.complete,
  };
}

export function flatten(blocks) {
  const out = [];
  const walk = (list) => {
    for (const b of list) {
      out.push(b);
      if (b.body) walk(b.body);
    }
  };
  walk(blocks);
  return out;
}

export function missionStatus(progress, mission) {
  const entry = progress.missions[mission.id];
  const done = entry ? entry.done.length : 0;
  const total = mission.objectives.length;
  return { done, total, complete: done === total, started: done > 0 };
}
