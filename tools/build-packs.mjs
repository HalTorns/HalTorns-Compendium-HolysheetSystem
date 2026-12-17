// Compile packs/_source/<pack>/*.json en bases LevelDB lisibles par Foundry (packs/<pack>).
import { compilePack } from "@foundryvtt/foundryvtt-cli";
import fs from "node:fs";
import path from "node:path";

const SRC = "packs/_source";
for (const name of fs.readdirSync(SRC)) {
  const dest = path.join("packs", name);
  fs.rmSync(dest, { recursive: true, force: true });
  await compilePack(path.join(SRC, name), dest, { log: false });
  console.log(`pack ${name} compilé`);
}
