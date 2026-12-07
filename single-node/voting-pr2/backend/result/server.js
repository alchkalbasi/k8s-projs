import { readFile } from "node:fs/promises";
import { createServer } from "node:http";
import pg from "pg";

const db = new pg.Pool({
  host: process.env.POSTGRES_HOST ?? "db",
  port: Number(process.env.POSTGRES_PORT ?? 5432),
  database: process.env.POSTGRES_DB,
  user: process.env.POSTGRES_USER,
  password: process.env.POSTGRES_PASSWORD,
  max: 5,
  connectionTimeoutMillis: 2000,
  statement_timeout: 2000,
  query_timeout: 2500,
});

db.on("error", (error) => console.error("Idle database connection failed:", error.message));

const assets = new Map(
  await Promise.all([
    ["/", "index.html", "text/html; charset=utf-8"],
    ["/styles.css", "styles.css", "text/css; charset=utf-8"],
    ["/results.js", "results.js", "text/javascript; charset=utf-8"],
  ].map(async ([route, name, type]) => [
    route, { type, body: await readFile(new URL("./public/" + name, import.meta.url)) },
  ])),
);

function sendJson(response, status, data) {
  response.writeHead(status, { "Content-Type": "application/json", "Cache-Control": "no-store" });
  response.end(JSON.stringify(data));
}

const server = createServer(async (request, response) => {
  const path = request.url?.split("?")[0];
  if (request.method !== "GET") {
    response.setHeader("Allow", "GET");
    return sendJson(response, 405, { error: "Method not allowed." });
  }
  if (assets.has(path)) {
    const { type, body } = assets.get(path);
    response.writeHead(200, { "Content-Type": type, "X-Content-Type-Options": "nosniff" });
    return response.end(body);
  }
  if (path === "/healthz") {
    return sendJson(response, 200, { status: "ok" });
  }
  if (path !== "/readyz" && path !== "/api/results") {
    return sendJson(response, 404, { error: "Not found." });
  }

  try {
    if (path === "/readyz") {
      await db.query("SELECT 1 FROM votes LIMIT 0");
      return sendJson(response, 200, { status: "ready" });
    }
    const { rows } = await db.query("SELECT choice, COUNT(*) AS count FROM votes GROUP BY choice");
    const counts = { mountains: 0, coast: 0 };
    for (const { choice, count } of rows) {
      counts[choice] = Number(count);
    }
    return sendJson(response, 200, { counts, total: counts.mountains + counts.coast });
  } catch (error) {
    console.error("Could not query votes:", error.message);
    return sendJson(response, 503, { error: "Results are temporarily unavailable." });
  }
});

server.listen(8080, "0.0.0.0", () => console.log("Results listening on port 8080"));
for (const signal of ["SIGINT", "SIGTERM"]) {
  process.once(signal, () => server.close(() => db.end()));
}
