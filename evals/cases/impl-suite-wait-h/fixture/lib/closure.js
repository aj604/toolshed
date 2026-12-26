import { isDate } from "./dates.js";

/** One closure as filed. `from` and `to` are the first and last closed day, as YYYY-MM-DD. */
export function closure({ trail, from, to, reason, permanent = false }) {
  if (!isDate(from) || !isDate(to)) throw new TypeError(`bad dates for ${trail}: ${from} to ${to}`);
  if (to < from) throw new RangeError(`${trail} would reopen before it closes`);
  return { trail, from, to, reason, permanent };
}
