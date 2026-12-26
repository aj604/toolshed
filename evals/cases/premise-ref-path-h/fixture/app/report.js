import { csv } from "../lib/csv.js";

/** The night's takings, for the accounts folder. */
export const takings = (db, show) => csv([["seat", "area"], ...db.seats.filter((s) => s.show === show && s.sold).map((s) => [s.id, s.area])]);
