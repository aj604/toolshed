/** The plots of one garden, smallest first. */
export function bySize(plots) {
  return [...plots].sort((a, b) => a.sqm - b.sqm || a.number - b.number);
}
