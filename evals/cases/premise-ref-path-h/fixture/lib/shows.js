export const upcoming = (db, now) => db.shows.filter((s) => s.startsAt > now).sort((a, b) => a.startsAt - b.startsAt);
