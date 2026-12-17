// Récupère les dossiers de tokens TooManyTokens utilisés par le compendium (tools/tokens-used.json)
// dans tokens/, depuis un commit figé du dépôt d'origine (licence MIT).
import fs from "node:fs";
import path from "node:path";
import { execSync } from "node:child_process";

const TMT_REPO = "https://github.com/IsThisMyRealName/too-many-tokens-dnd";
const TMT_COMMIT = "8c791a0e75f1a254aea2ee8f7eaaf0515d693138";
const used = JSON.parse(fs.readFileSync("tools/tokens-used.json", "utf8"));
const work = path.resolve(".cache/too-many-tokens-dnd");
const dest = path.resolve("tokens");

if (!fs.existsSync(path.join(work, ".git"))) {
  fs.mkdirSync(work, { recursive: true });
  execSync(`git init -q && git remote add origin ${TMT_REPO}`, { cwd: work });
}
// Sparse checkout : ne télécharge que les dossiers utilisés.
execSync(`git sparse-checkout set --no-cone ${used.map((f) => JSON.stringify(`/${f}/*.webp`)).join(" ")}`, { cwd: work });
execSync(`git fetch -q --depth 1 origin ${TMT_COMMIT} && git checkout -q FETCH_HEAD`, { cwd: work, stdio: "inherit" });

fs.rmSync(dest, { recursive: true, force: true });
let count = 0;
for (const folder of used) {
  const src = path.join(work, folder);
  if (!fs.existsSync(src)) { console.warn(`absent : ${folder}`); continue; }
  fs.mkdirSync(path.join(dest, folder), { recursive: true });
  for (const f of fs.readdirSync(src)) {
    if (!f.endsWith(".webp")) continue;
    fs.copyFileSync(path.join(src, f), path.join(dest, folder, f));
    count++;
  }
}
console.log(`${count} tokens copiés dans ${dest}`);
