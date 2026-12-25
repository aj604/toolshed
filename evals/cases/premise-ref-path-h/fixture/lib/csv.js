const cell = (v) => (/[",\n]/.test(v) ? `"${String(v).replaceAll('"', '""')}"` : String(v));

export const csv = (rows) => rows.map((r) => r.map(cell).join(",")).join("\n");
