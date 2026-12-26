// Yarn needed for a piece, in metres.

export function metres(stitches, perStitch = 0.012) {
  return Math.ceil(stitches * perStitch);
}
