const DAY = 24 * 60 * 60_000;

export function refundable(show, now) {
  return show.startsAt - now > 2 * DAY;
}
