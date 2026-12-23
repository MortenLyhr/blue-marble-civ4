#!/usr/bin/env python3
"""Blue Marble 4.50 by Kai Fiebach as one zip a part, from the Windows installer's own data (mod.zip, mods.txt:
which file goes where, and to which part). No picture is changed. make-parts.py <win-installed folder> <out>"""
import hashlib, os, re, sys, zipfile
src, out = sys.argv[1:3]
text = open(f"{src}/mods.txt", "rb").read().decode("cp1252").split("\n")
z = zipfile.ZipFile(f"{src}/mod.zip"); names = {n.lower(): n for n in z.namelist()}
sha = lambda b: hashlib.sha256(b).hexdigest()
def installed(root):  # what the installer really wrote, by path
    o = {}
    for a, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(a, f); o[os.path.relpath(p, root).replace(os.sep, "/").lower()] = sha(open(p, "rb").read())
    return o
docs = {}
for g in ("Civ4", "Warlords", "Beyond the Sword"):
    for k, v in installed(f"{src}/documents/{g}/CustomAssets").items(): assert docs.setdefault(k, v) == v, k
game = installed(f"{src}/game/Civ4")
start = next(i for i, l in enumerate(text) if l.startswith("!About_Install_Button")); end = next(i for i, l in enumerate(text) if l.startswith("!About_InstLow_Button"))
WHERE = {"1": "Terrain", "3": "Backgrounds", "4": "Leaderheads", None: "Backgrounds"}
parts, seen = {}, set()
def put(part, path, data, info): parts.setdefault(part, {})[path] = (data, info)
for l in text[start:end]:
    m = re.match(r"(?:\^\d)?>(?!<no>|[!?])((?:<[^>]*>)*)([^,<]+),(.+?)\s*$", l)
    if not m: continue
    flags, a, b = m.groups(); a = "mods/BlueMarble/" + a.strip().replace("\\", "/"); b = b.replace("\\", "/")
    if a.lower() not in names: print("no source:", a, "->", b); continue
    sel = re.search(r"<sel0?(\d)>", flags); sel = sel and sel.group(1); info = z.getinfo(names[a.lower()]); data = z.read(info)
    if "CSIDL_PERSONAL" in flags:
        path = b.split("/CustomAssets/", 1)[1]
        if "<rad06>" in flags or "<rad07>" in flags:  # (the installer's other terrain styles, not what it installs unasked)
            put("Terrain-brighter" if "<rad06>" in flags else "Terrain-darker", "CustomAssets/" + path, data, info); continue
        assert docs.get(path.lower()) == sha(data), path; seen.add(path.lower())
        put("Cursors" if sel == "2" else WHERE[sel], "CustomAssets/" + path, data, info)
    elif "<rad06>" in flags or "<rad07>" in flags: continue
    elif "/themes/" in b.lower() and "final frontier" not in b.lower(): assert game.get(b.lower()) == sha(data), b; put("Fonts-and-colours", "Resource/Themes/Civ4/Civ4Theme_Common.thm", data, info)
    elif b.lower().startswith("beyond the sword/") and ("/mods/" in b.lower() or "/blackhole/" in b.lower() or "/finalfrontier/" in b.lower()):
        assert game.get(b.lower()) == sha(data), b; put("Final-Frontier-and-Next-War", b.split("/", 1)[1], data, info)
assert seen == set(docs), set(docs) ^ seen
OVER = "First unzip BlueMarble-Terrain.zip, then this one over it: it replaces a few of its files.\nTo go back, unzip BlueMarble-Terrain.zip once more.\n"
HOW = {
 "docs": "Put it in: Documents\\My Games\\Beyond the Sword\\ (for Warlords or the first game: their folder in My Games).\nUnzip there, so that the zip's CustomAssets folder joins the one that is there.\nTo remove it, delete the same files again.\nSome mods, such as BUG, can switch CustomAssets off (NoCustomAssets in the mod's .ini file).",
 "Fonts-and-colours": "Put it in: the game's own folder, the one named \"Beyond the Sword\" (for Warlords: \"Warlords\"; for the first game: the main folder).\nIt REPLACES Resource\\Themes\\Civ4\\Civ4Theme_Common.thm: make a copy of that file first. To remove it, put your copy back.",
 "Final-Frontier-and-Next-War": "Put it in: the game's own folder, the one named \"Beyond the Sword\".\nIt REPLACES files of the Final Frontier and Next War mods: make a copy of the Mods and Assets folders first. To remove it, put your copy back."}
README = """Blue Marble 4.50 for Sid Meier's Civilization IV: {part}
{line}

Made by Kai Fiebach ("ColdFever"), based on images of NASA's Blue Marble Project.
This zip was packed by MortenLyhr (GitHub), who is NOT the author or owner of Blue Marble,
with Kai Fiebach's blessing (December 2026). The files themselves are unchanged.

{how}

Free of charge, for non-commercial use only. Any commercial use requires permission.
Provided "as is", without any warranty.
https://github.com/MortenLyhr/blue-marble-civ4
"""
os.makedirs(out, exist_ok=True); sums = []
for part, files in sorted(parts.items()):
    name = f"BlueMarble-{part}.zip"; title = part.replace("-", " ")
    with zipfile.ZipFile(f"{out}/{name}", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as o:
        def add(path, data, when):
            i = zipfile.ZipInfo(path, when); i.compress_type = zipfile.ZIP_DEFLATED; i.external_attr = 0o644 << 16; i.create_system = 3; o.writestr(i, data, compresslevel=9)
        add(f"Blue Marble {title} - readme.txt", README.format(part=title, line="=" * (52 + len(title)), how=(OVER if part.startswith("Terrain-") else "") + HOW.get(part, HOW["docs"])).replace("\n", "\r\n").encode(), (2026, 12, 23, 0, 0, 0))
        for path, (data, info) in sorted(files.items()): add(path, data, info.date_time)
    b = open(f"{out}/{name}", "rb").read(); sums.append(f"{sha(b)}  {name}"); print(f"{len(files):4} files {len(b):>10} {name}")
open(f"{out}/SHA256SUMS.txt", "w").write("\n".join(sums) + "\n")
print("installed files covered:", len(seen), "of", len(docs))
