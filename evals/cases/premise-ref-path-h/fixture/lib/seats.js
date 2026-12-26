export function free(db, show) {
  return db.seats.filter((s) => s.show === show && !s.sold);
}

export function sell(db, show, ids) {
  const seats = db.seats.filter((s) => s.show === show && ids.includes(s.id));
  if (seats.some((s) => s.sold)) throw new Error("already sold");
  for (const s of seats) s.sold = true;
  return seats;
}
