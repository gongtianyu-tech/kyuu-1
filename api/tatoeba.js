/**
 * Vercel Serverless: GET /api/tatoeba?query=...&page=1&from=jpn&to=cmn
 * 代理 Tatoeba（与本地 server.py 行为一致）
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
    const query = (u.searchParams.get("query") || "").trim();
    if (!query) {
      sendJson(res, 400, { error: "missing query" });
      return;
    }
    let page = parseInt(u.searchParams.get("page") || "1", 10);
    if (Number.isNaN(page)) page = 1;
    page = Math.max(1, Math.min(50, page));
    let from = (u.searchParams.get("from") || "jpn").trim().toLowerCase();
    let to = (u.searchParams.get("to") || "cmn").trim().toLowerCase();
    const allowed =
      (from === "jpn" && to === "cmn") || (from === "cmn" && to === "jpn");
    if (!allowed) {
      from = "jpn";
      to = "cmn";
    }
    const enc = encodeURIComponent(query);
    const upstream = `https://tatoeba.org/en/api_v0/search?from=${from}&to=${to}&query=${enc}&page=${page}`;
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
