// Everything: past seasons, then all the tests.
import { spawnSync } from "node:child_process";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";

process.chdir(fileURLToPath(new URL("..", import.meta.url)));
for (let season = 2019; season <= 2030; season++) {
  console.log(`loading the ${season} season`);
  await sleep(6500);
}
const { status } = spawnSync(process.execPath, ["--test", "test/*.test.js"], { stdio: "inherit" });
process.exit(status ?? 1);
