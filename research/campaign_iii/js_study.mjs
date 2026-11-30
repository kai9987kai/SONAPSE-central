// Campaign III: call a browser lab's own exported study function in Node (no DOM, no page edits).
//   node js_study.mjs --module src/engine.js --fn runStudy --config '{"seed":7}' --out c3_out/study.json
// The module path is resolved against the current working directory (the pinned fresh copy of the lab).
import { pathToFileURL } from "node:url";
import { resolve, dirname } from "node:path";
import { mkdirSync, writeFileSync, readFileSync } from "node:fs";
import { createHash } from "node:crypto";

const args = Object.fromEntries(process.argv.slice(2).reduce((acc, v, i, a) => (v.startsWith("--") ? [...acc, [v.slice(2), a[i + 1]]] : acc), []));
const modPath = resolve(args.module);
const mod = await import(pathToFileURL(modPath).href);
const fn = mod[args.fn];
if (typeof fn !== "function") throw new Error(`${args.fn} is not exported by ${args.module}`);
const config = args.config ? JSON.parse(args.config) : {};
const t0 = performance.now();
// Second argument: a no-op function that also carries metadata, so it serves as either onProgress or metadata.
const second = Object.assign(() => {}, { source: "campaign_iii_js_study" });
const result = await fn(config, second);
const out = {
  module: args.module, fn: args.fn, config,
  module_sha256: createHash("sha256").update(readFileSync(modPath)).digest("hex"),
  seconds: (performance.now() - t0) / 1000, result,
};
mkdirSync(dirname(resolve(args.out)), { recursive: true });
writeFileSync(resolve(args.out), JSON.stringify(out, null, 1));
console.log(JSON.stringify({ steps: 0, native_counter: "js_study_evaluation" }));
