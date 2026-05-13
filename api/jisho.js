/**
 * Vercel Serverless: GET /api/jisho?keyword=...
 */
const UA = "Mozilla/5.0 (compatible; ja-en-zh-translator/1.0)";

function sendJson(res, status, body) {
  res.statusCode = status;
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  res.setHeader("Cache-Control", "private, max-age=60");
  res.end(JSON.stringify(body));
}

module.exports = async (req, res) => {
  if (req.method !== "GET") {
    res.statusCode = 405;
    res.end("Method Not Allowed");
    return;
  }
  try {
    const u = new URL(req.url || "/", "http://local");
    const kw = (u.searchParams.get("keyword") || "").trim();
    if (!kw) {
      sendJson(res, 400, { error: "missing keyword" });
      return;
    }
    const enc = encodeURIComponent(kw);
    const upstream = `https://jisho.org/api/v1/search/words?keyword=${enc}`;
    const r = await fetch(upstream, { headers: { "User-Agent": UA } });
    const text = await r.text();
    let data;
    try {
      data = JSON.parse(text);
    } catch {
      sendJson(res, 502, { error: "invalid JSON from upstream" });
      return;
    }
    const status = r.ok ? 200 : r.status;
    sendJson(res, status, data);
  } catch (e) {
    sendJson(res, 500, { error: String(e && e.message ? e.message : e) });
  }
};
