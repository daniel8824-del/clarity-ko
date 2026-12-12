// Thin wrapper over prose_stats_ko.wasm (C ABI, no wasm-bindgen, no imports).
// const ps = await loadProseStatsKo(fetch("prose_stats_ko.wasm"));  // or bytes
// ps.analyze(text) -> object, ps.analyzeJson(text) -> Python-identical JSON, ps.report(text) -> text
export async function loadProseStatsKo(source) {
  const res = await source;
  const bytes = res instanceof Response ? await res.arrayBuffer() : res;
  const { instance } = await WebAssembly.instantiate(bytes, {});
  const { memory, alloc, dealloc, analyze_json, report_text } = instance.exports;
  const enc = new TextEncoder();
  const dec = new TextDecoder();
  function call(fn, text) {
    const input = enc.encode(text);
    const ptr = alloc(input.length) >>> 0;
    new Uint8Array(memory.buffer, ptr, input.length).set(input);
    let out;
    try { out = fn(ptr, input.length) >>> 0; } finally { dealloc(ptr, input.length); }
    if (out === 0) throw new Error("prose_stats_ko: input is not UTF-8");
    const len = new DataView(memory.buffer).getUint32(out, true);
    const result = dec.decode(new Uint8Array(memory.buffer, out + 4, len));
    dealloc(out, len + 4);
    return result;
  }
  return {
    analyzeJson: (text) => call(analyze_json, text),
    analyze: (text) => JSON.parse(call(analyze_json, text)),
    report: (text) => call(report_text, text),
  };
}
