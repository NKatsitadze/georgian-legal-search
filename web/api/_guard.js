// Checks shared by every server function: POST only, our own pages only, a per-visitor request limit, and a
// valid Georgian question. Questions are never logged or stored.
const PRODUCTION = "georgian-legal-search-web.vercel.app";

function allowedHosts() {
  // Vercel sets these to the deployment's own hostnames, so preview deployments can call their own functions.
  // VERCEL_PROJECT_PRODUCTION_URL is the project's production domain, which keeps working if the name changes.
  return [PRODUCTION, "localhost", process.env.VERCEL_URL, process.env.VERCEL_BRANCH_URL,
    process.env.VERCEL_PROJECT_PRODUCTION_URL].filter(Boolean);
}

function allowedOrigin(origin) {
  try { return allowedHosts().includes(new URL(origin).hostname); } catch { return false; }
}

// One limiter per function: `count` requests per visitor IP per `windowMs`, per function instance (best effort;
// the spending cap is the API account's prepaid credit with auto-reload off).
export function limiter(count, windowMs = 10 * 60 * 1000) {
  const seen = new Map();
  return (ip) => {
    const now = Date.now();
    const recent = (seen.get(ip) || []).filter((t) => now - t < windowMs);
    recent.push(now);
    seen.set(ip, recent);
    if (seen.size > 5000) seen.clear();
    return recent.length > count;
  };
}

export const MAX_CHARS = 500;

export function question(v) {
  const q = typeof v === "string" ? v.trim() : "";
  return q && q.length <= MAX_CHARS && /[ა-ჰ]/.test(q) ? q : null;
}

// Returns true when the request may go on; otherwise it has already answered with an error.
export function guard(req, res, isLimited) {
  res.setHeader("Cache-Control", "no-store");
  if (req.method !== "POST") { res.status(405).json({ error: "POST only" }); return false; }
  if (!allowedOrigin(req.headers.origin || "")) { res.status(403).json({ error: "forbidden" }); return false; }
  const ip = String(req.headers["x-forwarded-for"] || req.socket?.remoteAddress || "").split(",")[0].trim();
  if (isLimited(ip)) { res.status(429).json({ error: "too many requests" }); return false; }
  return true;
}
