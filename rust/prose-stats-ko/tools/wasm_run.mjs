// node tools/wasm_run.mjs <wasm> <input.txt> <out.json> <out.txt>
// Runs the wasm build through web/prose_stats_ko.js and writes what `print()` would.
import { readFileSync, writeFileSync } from "node:fs";
import { loadProseStatsKo } from "../web/prose_stats_ko.js";

const [wasm, input, outJson, outReport] = process.argv.slice(2);
const ps = await loadProseStatsKo(readFileSync(wasm));
// Python's open() reads with universal newlines.
const text = readFileSync(input, "utf8").replace(/\r\n?/g, "\n");
writeFileSync(outJson, ps.analyzeJson(text) + "\n");
writeFileSync(outReport, ps.report(text) + "\n");
