// Python syntax highlighting for the code editor and the generated-code view.
// Pure: turns source text into [kind, text] tokens; the page renders each as a
// <span class="tok-kind"> with textContent, so no markup is ever built from
// the source.

const KEYWORDS = new Set(
  "False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield".split(" "),
);
const BUILTINS = new Set("print range len int float str abs min max round sum list dict tuple set bool enumerate zip open".split(" "));

// Longest-first, anchored at the current position (sticky).
const RULES = [
  ["comment", /#[^\n]*/y],
  ["string", /[rRbBfF]{0,2}("""[\s\S]*?(?:"""|$)|'''[\s\S]*?(?:'''|$)|"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?)/y],
  ["number", /(?:0[xX][0-9a-fA-F_]+|0[bB][01_]+|(?:\d[\d_]*)?\.?\d[\d_]*(?:[eE][+-]?\d+)?)j?/y],
  ["name", /[A-Za-z_][A-Za-z0-9_]*/y],
  ["space", /[ \t]+|\n/y],
  ["op", /[^\sA-Za-z0-9_#"']+/y],
];

/** @returns {[string, string][]} */
export function tokenize(src) {
  const out = [];
  let i = 0;
  let afterDef = false;
  while (i < src.length) {
    let matched = false;
    for (const [kind, re] of RULES) {
      re.lastIndex = i;
      const m = re.exec(src);
      if (!m || m[0] === "") continue;
      let k = kind;
      if (kind === "name") {
        if (KEYWORDS.has(m[0])) k = "keyword";
        else if (afterDef) k = "def";
        else if (BUILTINS.has(m[0])) k = "builtin";
        afterDef = m[0] === "def" || m[0] === "class";
      } else if (kind !== "space") afterDef = false;
      const last = out[out.length - 1];
      if (last && last[0] === k && (k === "space" || k === "op")) last[1] += m[0];
      else out.push([k, m[0]]);
      i += m[0].length;
      matched = true;
      break;
    }
    if (!matched) {
      out.push(["op", src[i]]);
      i += 1;
    }
  }
  return out;
}

/** Fills `el` with highlighted spans for `src` (textContent only). */
export function renderHighlighted(el, src) {
  const frag = document.createDocumentFragment();
  for (const [kind, text] of tokenize(src)) {
    if (kind === "space" || kind === "op" || kind === "name") {
      frag.append(text);
      continue;
    }
    const span = document.createElement("span");
    span.className = `tok-${kind}`;
    span.textContent = text;
    frag.append(span);
  }
  el.replaceChildren(frag);
}
