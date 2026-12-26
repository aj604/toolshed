// Draws a pattern as a text chart, last row on top.

export function chart(pattern) {
  return pattern.rows.map((row) => row.join(" ")).reverse().join("\n");
}

export function size(pattern) {
  return { rows: pattern.rows.length, stitches: pattern.rows[0].length };
}
