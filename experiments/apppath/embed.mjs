// Embed texts with the lite 8-bit model exactly as the browser app will: Transformers.js, mean pooling, normalized.
//   node embed.mjs <in.json: array of strings> <out.f32>
import { pipeline } from "@huggingface/transformers";
import { readFileSync, writeFileSync } from "node:fs";

const [inp, out] = process.argv.slice(2);
const texts = JSON.parse(readFileSync(inp, "utf8"));
const extract = await pipeline("feature-extraction", "nkatsitadze/georgian-e5-small-lite", { dtype: "q8" });
const dim = 384, vecs = new Float32Array(texts.length * dim);
const t0 = Date.now();
for (let i = 0; i < texts.length; i += 16) {
  const batch = texts.slice(i, i + 16);
  const t = await extract(batch, { pooling: "mean", normalize: true });
  vecs.set(t.data, i * dim);
  if ((i / 16) % 50 === 0) console.error(`${i + batch.length}/${texts.length}`);
}
writeFileSync(out, Buffer.from(vecs.buffer));
console.error(`done: ${texts.length} texts in ${((Date.now() - t0) / 1000).toFixed(1)} s`);
