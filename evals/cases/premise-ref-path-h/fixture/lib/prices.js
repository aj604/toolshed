import { readFileSync } from "node:fs";

const pence = JSON.parse(readFileSync(new URL("../config/prices.json", import.meta.url)));

export const total = (seats) => seats.reduce((sum, s) => sum + pence[s.area], 0);
