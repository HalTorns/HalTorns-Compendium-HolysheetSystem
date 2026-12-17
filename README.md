# HalTorns - Compendium HolySheet System

Module FoundryVTT **v14** qui ajoute des compendiums prêts à l'emploi pour le
système **HolySheet** (D100 roll-under) : le contenu D&D SRD converti au D100.

## Contenu

| Dossier | Compendium | Contenu |
| --- | --- | --- |
| HolySheet - D&D SRD | Créatures et PNJ | 784 créatures et personnages SRD convertis au D100 |
| | Objets / Sorts / Capacités | Équipement, sorts (SRD 5.1 et 5.2), capacités de classe et de monstre |
| | Règles / Tables | Journaux de règles et tables aléatoires SRD |

## Installation

Dans Foundry : *Modules complémentaires > Installer un module*, puis coller l'URL du manifeste :

```text
https://github.com/HalTorns/HalTorns-Compendium-HolysheetSystem/releases/latest/download/module.json
```

Illustrations :

- **Tokens** (inclus, environ 500 Mo) : plus de 13 000 variantes pour 277 créatures,
  tirées au hasard à chaque pose. Images issues de
  [TooManyTokens - DnD](https://github.com/IsThisMyRealName/too-many-tokens-dnd) de
  Jonathan Held, sous licence MIT (voir `LICENSE-TooManyTokens`). Aucun module tiers requis.
- **Portraits et tokens fixes** : système **dnd5e**, à installer (inutile de l'activer dans le monde).
  Il fournit les 725 portraits et les tokens des créatures sans variantes (environ 210). Ces images
  (Forgotten Adventures) ne sont pas redistribuables, elles restent donc dans dnd5e.

## Règles de conversion D&D → HolySheet

- Aptitudes : valeur D&D × 3 (10 → 30). Intelligence = max(INT, SAG).
- Compétences : 30 + 5 × (modificateur + maîtrise × niveau de maîtrise), bornées 5-95.
  Combat rapproché / à distance : 30 + 5 × (modificateur + maîtrise).
- PV : PV D&D ÷ 3 (minimum 4). Armure : (CA − 10) ÷ 2.
- Niveau = facteur de puissance. Les statistiques D&D d'origine restent dans la description.
- Les liens et jets propres à dnd5e (`[[/attack]]`, `@UUID[...]`) sont retirés du texte.

## Développement

Les documents sont versionnés en JSON dans `packs/_source/`.

```bash
npm install
npm run tokens    # récupère les tokens utilisés (TooManyTokens, commit figé)
npm run build     # compile packs/_source -> packs/<pack> (LevelDB)
npm run package   # build + dist/<id>.zip + dist/module.json
```

`tools/convert.py` est le script de conversion d'origine (à partir de l'export de
l'ancien module `holysheet-dnd-compendiums`).

## Licences

- Code : MIT (voir `LICENSE`).
- Contenu D&D : *System Reference Document 5.1 et 5.2* de Wizards of the Coast,
  sous licence Creative Commons Attribution 4.0 (voir `LICENSE`).
