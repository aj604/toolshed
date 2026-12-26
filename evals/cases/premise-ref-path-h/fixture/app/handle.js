import { routes } from "./routes.js";

function match(method, path) {
  for (const [key, run] of Object.entries(routes)) {
    const [verb, shape] = key.split(" ");
    const found = verb === method && path.match(new RegExp(`^${shape.replace(/:(\w+)/g, "(?<$1>[^/]+)")}$`));
    if (found) return { run, params: { ...found.groups } };
  }
}

export async function handle(req, res, db, clock) {
  const hit = match(req.method, req.url);
  if (!hit) return res.writeHead(404).end();
  let text = "";
  for await (const part of req) text += part;
  const out = hit.run({ params: hit.params, body: text ? JSON.parse(text) : {} }, db, clock);
  res.writeHead(200, { "content-type": "application/json" }).end(JSON.stringify(out));
}
