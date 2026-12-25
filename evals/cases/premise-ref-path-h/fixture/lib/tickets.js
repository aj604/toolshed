export function ticket(show, seat, name) {
  return [show.title, new Date(show.startsAt).toUTCString(), `Seat ${seat.id}`, name].join("\n");
}
