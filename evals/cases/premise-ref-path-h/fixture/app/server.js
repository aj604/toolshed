import http from "node:http";
import { handle } from "./handle.js";

const db = { shows: [], seats: [], holds: [], audit: [], nextId: 1 };
const clock = { now: () => Date.now() };

http.createServer((req, res) => handle(req, res, db, clock)).listen(process.env.PORT ?? 8080);
