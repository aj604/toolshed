import { readFileSync } from "node:fs";

/** The departures of one service day, as the operator writes them: `{ stop, route, headsign, departure }`. */
export function read(path = "feeds/today.json") {
  return JSON.parse(readFileSync(path, "utf8")).departures;
}
