import { free, sell } from "../lib/seats.js";
import { upcoming } from "../lib/shows.js";

export const routes = {
  "GET /shows": (req, db, clock) => upcoming(db, clock.now()),
  "GET /shows/:show/seats": (req, db) => free(db, req.params.show),
  "POST /shows/:show/sales": (req, db) => sell(db, req.params.show, req.body.seats),
};
