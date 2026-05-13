/**
 * Vercel Serverless: GET /api/health
 */
module.exports = (req, res) => {
  res.statusCode = 200;
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  res.setHeader("Cache-Control", "private, max-age=60");
  res.end(JSON.stringify({ ok: true, service: "ja-zh-translator" }));
};
