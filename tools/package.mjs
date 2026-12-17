// Crée dist/<id>.zip (contenu installable) + dist/module.json pour la release GitHub.
import fs from "node:fs";
import { execSync } from "node:child_process";

const manifest = JSON.parse(fs.readFileSync("module.json", "utf8"));
fs.rmSync("dist", { recursive: true, force: true });
fs.mkdirSync("dist");
const packs = manifest.packs.map((p) => p.path).join(" ");
execSync(`zip -qr dist/${manifest.id}.zip module.json README.md LICENSE ${packs}`, { stdio: "inherit" });
fs.copyFileSync("module.json", "dist/module.json");
console.log(`dist/${manifest.id}.zip prêt`);
