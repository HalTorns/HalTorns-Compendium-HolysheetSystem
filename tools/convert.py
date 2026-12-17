"""Conversion du contenu D&D SRD (ancien module holysheet-dnd-compendiums) vers le système HolySheet.

Entrées : dumps JSON des bases LevelDB (clé/valeur) produits par tools/dump-leveldb.mjs.
Sortie  : packs/_source/<pack>/<doc>.json, au format attendu par @foundryvtt/foundryvtt-cli
          (un fichier par document, documents embarqués inline, champ _key).
"""
import json, re, os, sys, math, random, string, unicodedata, urllib.parse, collections, shutil

DUMP, OUT = sys.argv[1], sys.argv[2]
MODULE_ID = "haltorns-compendium-holysheetsystem"
MYSTERY = "icons/svg/mystery-man.svg"
PAID_PREFIXES = ("modules/dnd-players-handbook", "modules/dnd-dungeon-masters-guide", "modules/dnd-monster-manual")
random.seed(42)

def load(name):
    return json.load(open(os.path.join(DUMP, name), encoding="utf-8"))

def rid():
    return "".join(random.choice(string.ascii_letters + string.digits) for _ in range(16))

# ---------------------------------------------------------------- nettoyage HTML
# Les textes D&D contiennent des « enrichers » propres au système dnd5e : sans dnd5e
# ils s'affichent en texte brut ([[/attack]], @UUID[...]) ou en liens morts.
def clean_html(s):
    if not isinstance(s, str) or not s:
        return s
    s = re.sub(r"@(?:UUID|Compendium|Embed|Item|Actor|JournalEntry)\[[^\]]*\]\{([^}]*)\}", r"\1", s)
    s = re.sub(r"@Embed\[[^\]]*\]", "", s)
    s = re.sub(r"@(?:UUID|Compendium|Item|Actor|JournalEntry)\[([^\]]*)\]", lambda m: m.group(1).split(".")[-1], s)
    s = re.sub(r"&Reference\[([^\]\s]*)[^\]]*\]\{([^}]*)\}", r"\2", s)
    s = re.sub(r"&Reference\[([^\]\s]*)[^\]]*\]", lambda m: m.group(1).split("=")[-1], s)
    s = re.sub(r"\[\[[^\]]*\]\]\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\[\[/(?:r|roll|gmr|br|pr)\s+([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\[\[lookup @name[^\]]*\]\]", "la créature", s)
    s = re.sub(r"\[\[[^\]]*\]\]\.?", "", s)
    # Restes tronqués par l'ancienne conversion (crochet fermant manquant).
    s = re.sub(r"\[\[/(?:damage|r|roll)\s+([0-9d+\- ]+)[^\]]*\]", r"\1", s)
    s = re.sub(r"\[\[[^\]]*\]?\.?", "", s)
    s = re.sub(r"@(?:UUID|Compendium|Embed)\[[^\]<]*\]?", "", s)
    s = re.sub(r"@UUID(?!\[)", "", s)
    s = s.replace("<td>null ft</td>", "<td>-</td>")
    return s

def clean_tree(o):
    if isinstance(o, dict):
        return {k: clean_tree(v) for k, v in o.items()}
    if isinstance(o, list):
        return [clean_tree(v) for v in o]
    if isinstance(o, str) and ("[[" in o or "@" in o or "&Reference" in o):
        return clean_html(o)
    return o

def fix_paid_images(o):
    """Les modules officiels payants (dnd-players-handbook, dnd-dungeon-masters-guide…)
    ne sont pas installés partout : leurs images sont remplacées par une image générique."""
    if isinstance(o, dict):
        return {k: (MYSTERY if isinstance(v, str) and v.startswith(PAID_PREFIXES) else fix_paid_images(v)) for k, v in o.items()}
    if isinstance(o, list):
        return [fix_paid_images(v) for v in o]
    return o

def strip_doc(v):
    v = dict(v)
    v["ownership"] = {"default": 0}
    st = dict(v.get("_stats") or {})
    for k in ("compendiumSource", "duplicateSource", "exportSource"):
        st[k] = None
    v["_stats"] = st
    return v

# ---------------------------------------------------------------- D&D → D100
def mod(score):
    return math.floor((float(score or 10) - 10) / 2)

def prof_from_cr(cr):
    cr = float(cr or 0)
    return 2 + max(0, math.ceil(cr) - 1) // 4

def pct(x):
    return int(max(5, min(95, round(x))))

SKILLS = {  # clé HolySheet : (compétence dnd5e, caractéristique de repli)
    "courir-sauter": ("ath", "str"), "discretion": ("ste", "dex"), "intimider": ("itm", "cha"),
    "mentir-convaincre": ("dec", "cha"), "perception": ("prc", "wis"), "psychologie": ("ins", "wis"),
    "reflexes": ("acr", "dex"), "soigner": ("med", "wis"), "survie": ("sur", "wis"),
}

def convert_dnd_actor(v):
    v = strip_doc(v)
    s = dict(v["system"])
    ab = s.get("aptitudeValues") or {}
    if "str" in ab:  # pas encore converti en clés HolySheet
        sc = {k: float(ab.get(k, 10) or 10) for k in ("str", "dex", "con", "int", "wis", "cha")}
        mult = s.get("commonSkillValues") or {}
        prof = prof_from_cr(s.get("level"))
        s["aptitudeValues"] = {
            "force": pct(sc["str"] * 3), "dexterite": pct(sc["dex"] * 3), "endurance": pct(sc["con"] * 3),
            "intelligence": pct(max(sc["int"], sc["wis"]) * 3), "charisme": pct(sc["cha"] * 3),
        }
        skills = {k: pct(30 + 5 * (mod(sc[a]) + prof * float(mult.get(d, 0) or 0))) for k, (d, a) in SKILLS.items()}
        skills["mentir-convaincre"] = max(skills["mentir-convaincre"], pct(30 + 5 * (mod(sc["cha"]) + prof * float(mult.get("per", 0) or 0))))
        skills["survie"] = max(skills["survie"], pct(30 + 5 * (mod(sc["wis"]) + prof * float(mult.get("nat", 0) or 0))))
        skills["artisanat"] = pct(30 + 5 * mod(sc["int"]))
        skills["combat-rapproche"] = pct(30 + 5 * (max(mod(sc["str"]), mod(sc["dex"])) + prof))
        skills["combat-distance"] = pct(30 + 5 * (mod(sc["dex"]) + prof))
        s["commonSkillValues"] = skills
        hp = int((s.get("resources") or {}).get("pv", {}).get("max") or 10)
        pv = max(4, round(hp / 3))
        ac = int((s.get("resources") or {}).get("armure", {}).get("value") or 10)
        s["resources"] = {"pv": {"value": pv, "max": pv}, "armure": {"value": max(0, (ac - 10) // 2)}}
        s["currencies"] = {}
        for sk in s.get("specialSkills") or []:
            desc = sk.get("description") or ""
            if "<td>weapon</td>" in desc:
                sk["value"] = skills["combat-distance"] if re.search(r"<td>\d+ ft</td>", desc) and "Portee</th><td>5 ft" not in desc else skills["combat-rapproche"]
    s["level"] = int(max(0, math.floor(float(s.get("level") or 0))))
    v["system"] = s
    return fix_paid_images(clean_tree(v))

# ---------------------------------------------------------------- écriture
packs = collections.defaultdict(list)

def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")[:60] or "doc"

def add(pack, coll, v):
    v["_key"] = f"!{coll}!{v['_id']}"
    packs[pack].append(v)

def folder(pack, name, ftype, color=None, parent=None, sort=0):
    f = {"_id": rid(), "name": name, "type": ftype, "folder": parent, "sorting": "a", "sort": sort,
         "color": color, "description": "", "flags": {}}
    add(pack, "folders", f)
    return f["_id"]

def embed_keys(parent_coll, parent):
    """Ajoute les _key des documents embarqués (requis par foundryvtt-cli)."""
    sub = {"actors": ["items", "effects"], "items": ["effects"], "journal": ["pages"], "tables": ["results"]}
    for c in sub.get(parent_coll, []):
        for e in parent.get(c) or []:
            if isinstance(e, dict):
                e["_key"] = f"!{parent_coll}.{c}!{parent['_id']}.{e['_id']}"
                if c == "items":
                    embed_keys_item(parent_coll, parent, e)

def embed_keys_item(pc, parent, item):
    for e in item.get("effects") or []:
        e["_key"] = f"!{pc}.items.effects!{parent['_id']}.{item['_id']}.{e['_id']}"

# ---- D&D : acteurs
# Tokens aléatoires issus de TooManyTokens - DnD (MIT), copiés dans ce module (dossier tokens/,
# aucune dépendance à TooManyTokens) : chaque pose de la créature tire une variante du monstre.
TMT_ROOT = f"modules/{MODULE_ID}/tokens/"
TMT_USED = set()
_tmt_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "too-many-tokens-folders.json")
TMT = {f.lower().replace("-", " "): f for f in json.load(open(_tmt_path, encoding="utf-8"))}

def apply_tmt(v):
    folder_name = TMT.get(v["name"].lower().replace("-", " ").strip())
    if not folder_name:
        return v
    tok = v.setdefault("prototypeToken", {})
    tok.setdefault("texture", {})["src"] = f"{TMT_ROOT}{folder_name}/*.webp"
    tok["randomImg"] = True
    TMT_USED.add(folder_name)
    v.setdefault("flags", {}).setdefault(MODULE_ID, {})["tokenSource"] = "too-many-tokens-dnd"
    return v

rows = load("modules_holysheet-dnd-compendiums_packs_dnd-actors-holysheet.json")
for r in rows:
    coll = r["k"].split("!")[1]
    v = r["v"]
    if coll == "folders":
        add("dnd-acteurs", "folders", dict(v))
    elif coll == "actors":
        v = apply_tmt(convert_dnd_actor(v))
        v.setdefault("items", []); v.setdefault("effects", [])
        embed_keys("actors", v)
        add("dnd-acteurs", "actors", v)

# ---- D&D : objets, sorts, capacités (répartis en 3 compendiums, dossiers par catégorie)
ITEM_PACK = {
    "Sort DnD": "dnd-sorts", "Capacite DnD": "dnd-capacites", "Classe DnD": "dnd-capacites",
    "Sous-classe DnD": "dnd-capacites", "Origine DnD": "dnd-capacites", "Historique DnD": "dnd-capacites",
}
CAT_LABEL = {
    "Equipement DnD": "Équipement", "Arme DnD": "Armes", "Consommable DnD": "Consommables", "Butin DnD": "Butin",
    "Contenant DnD": "Contenants", "Outil DnD": "Outils", "Capacite DnD": "Capacités", "Classe DnD": "Classes",
    "Sous-classe DnD": "Sous-classes", "Origine DnD": "Origines", "Historique DnD": "Historiques",
}
SRC_LABEL = {"spells": "Sorts SRD 5.1 (2014)", "spells24": "Sorts SRD 5.2 (2024)"}
folders_cache = {}
for r in load("modules_holysheet-dnd-compendiums_packs_dnd-equipment-holysheet.json"):
    v = strip_doc(r["v"])
    cat = v["system"].get("category") or "Divers"
    pack = ITEM_PACK.get(cat, "dnd-objets")
    src = (v.get("flags", {}).get("holysheetDndCompendiums", {}) or {}).get("sourcePack", "")
    fname = SRC_LABEL.get(src) if pack == "dnd-sorts" else ("Capacités de monstres" if src.startswith("monsterfeatures") else CAT_LABEL.get(cat, cat))
    key = (pack, fname)
    if key not in folders_cache:
        folders_cache[key] = folder(pack, fname, "Item")
    v["folder"] = folders_cache[key]
    v.setdefault("effects", [])
    v = fix_paid_images(clean_tree(v))
    embed_keys("items", v)
    add(pack, "items", v)

# ---- D&D : règles et tables
for name, pack, coll in (("modules_holysheet-dnd-compendiums_packs_dnd-rules-holysheet.json", "dnd-regles", "journal"),
                         ("modules_holysheet-dnd-compendiums_packs_dnd-tables-holysheet.json", "dnd-tables", "tables")):
    for r in load(name):
        c = r["k"].split("!")[1]
        v = strip_doc(r["v"]) if c != "folders" else dict(r["v"])
        if c == "folders":
            add(pack, "folders", v); continue
        v = fix_paid_images(clean_tree(v))
        embed_keys(coll, v)
        add(pack, coll, v)

# ---------------------------------------------------------------- sortie
if os.path.isdir(OUT):
    shutil.rmtree(OUT)
for pack, docs in packs.items():
    d = os.path.join(OUT, pack); os.makedirs(d, exist_ok=True)
    for v in docs:
        coll = v["_key"].split("!")[1]
        prefix = "folder_" if coll == "folders" else ""
        fn = f"{prefix}{slug(v.get('name', 'doc'))}_{v['_id']}.json"
        json.dump(v, open(os.path.join(d, fn), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(pack, collections.Counter(v["_key"].split("!")[1] for v in docs))

# Liste des dossiers de tokens réellement utilisés : lue par tools/fetch-tokens.mjs.
json.dump(sorted(TMT_USED), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tokens-used.json"), "w", encoding="utf-8"), indent=0)
print("Dossiers de tokens utilisés :", len(TMT_USED))
