// Crée dist/<id>.zip (module installable, tokens compris) + dist/module.json pour la release.
import fs from "node:fs";
import { execSync } from "node:child_process";

const manifest = JSON.parse(fs.readFileSync("module.json", "utf8"));
fs.rmSync("dist", { recursive: true, force: true });
fs.mkdirSync("dist");
if (!fs.existsSync("tokens")) throw new Error("Dossier tokens/ absent : lancer d'abord npm run tokens");
const packs = manifest.packs.map((p) => p.path).join(" ");
// Les webp sont déjà compressés : -0 évite de les recompresser pour rien.
execSync(`zip -qr dist/${manifest.id}.zip module.json README.md LICENSE LICENSE-TooManyTokens ${packs}`, { stdio: "inherit" });
execSync(`zip -qr -0 dist/${manifest.id}.zip tokens`, { stdio: "inherit" });
fs.copyFileSync("module.json", "dist/module.json");
console.log(`dist/${manifest.id}.zip prêt`);

