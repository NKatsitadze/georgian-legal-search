// Local stand-in for Vercel: serves web/ as static files and runs web/api/<name>.js for /api/<name>, with the
// same req.body / res.status().json() helpers. Keys come from the environment (see src/legal_ai/devserver.py).
//   node devserver.mjs [port]
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { extname, normalize } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = fileURLToPath(new URL("../../web/", import.meta.url));
const PORT = Number(process.argv[2] || 8765);
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".png": "image/png", ".svg": "image/svg+xml", ".ico": "image/x-icon" };

createServer(async (req, res) => {
  const url = new URL(req.url, `http://localhost:${PORT}`);
  res.status = (c) => { res.statusCode = c; return res; };
  res.json = (o) => { res.setHeader("Content-Type", "application/json"); res.end(JSON.stringify(o)); return res; };
  try {
    const api = url.pathname.match(/^\/api\/([a-z]+)$/);
    if (api) {
      let raw = "";
      for await (const c of req) raw += c;
      try { req.body = raw ? JSON.parse(raw) : {}; } catch { req.body = {}; }
      const mod = await import(new URL(`../../web/api/${api[1]}.js`, import.meta.url));
      return await mod.default(req, res);
    }
    const path = normalize(url.pathname === "/" ? "/index.html" : decodeURIComponent(url.pathname));
    if (path.includes("..") || path.split("/").some((p) => p.startsWith("_") || p === "node_modules")) return res.status(404).end();
    const body = await readFile(ROOT + path.slice(1));
    res.setHeader("Content-Type", TYPES[extname(path)] || "application/octet-stream");
    res.end(body);
  } catch (e) {
    if (!res.headersSent) res.status(e.code === "ENOENT" ? 404 : 500).end();
  }
}).listen(PORT, () => console.log(`http://localhost:${PORT}/`));
