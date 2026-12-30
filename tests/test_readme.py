# the README's numbers, worked out again from results/. usage: python tests/test_readme.py
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def load(name):
    return json.loads((ROOT / "results" / f"{name}.json").read_text(encoding="utf-8"))


light = {f["name"].split(" (")[0]: f for f in load("lighting")["fits"]}
wall, edge = load("wall"), load("edge")


def total(mode, what):
    return sum(r[what] for r in wall["results"] if r["mode"] == mode)


fits = len(light)
tints, rooms = fits * len(wall["warms"]), fits * len(wall["rooms"])
plain, fixed = (dict(changes=total(m, "exposure_changes"), tints=total(m, "tint_kept"), rooms=total(m, "rooms_kept"))
                for m in ("off", "full"))
off, on = edge["totals"]["off"], edge["totals"]["full"]
by_fit = {(r["mode"], r["fit"].split(" (")[0]): r for r in edge["results"]}
brightness = [c for (mode, _), r in by_fit.items() if mode == "off" for c in r["changes"] if c["kind"] == "exposure"]
assert all(c["warned"] for c in brightness), "the alt text says every one of these had a warning"

quotes = [
    f"{plain['changes']} song changes across brightness, {plain['tints']} of {tints} tints keep the song, {plain['rooms']} of {rooms} walls keep it.",
    f"Wall color and brightness fixed: {fixed['changes']} changes, {fixed['tints']} of {tints}, {fixed['rooms']} of {rooms}.",
    f"It cut the song changes from {plain['changes']} to {fixed['changes']}, and every warm and cool tint kept the song ({fixed['tints']} of {tints}, up from {plain['tints']}).",
    f"only {fixed['rooms']} of {rooms} outfit and wall combos kept their song.",
    f"the square before each of the {len(brightness)} song changes was flagged",
    f"{on['warned']} of {on['changes']} changes had a warning first.",
    f"{off['warned']} of {off['changes']} changes came after a warning and {off['bside']} were the B-side the app had named.",
    f"there were {off['changes']} song changes and the app had warned before {off['warned']} of them. {off['bside']} turned into the exact B-side it named.",
    f"With the switch on it gave {on['warnings']} warnings and {on['false_alarms']} had no change after.",
    f"It gave {off['warnings']} warnings and {off['false_alarms']} of them had no song change right after, {by_fit['off', 'Sample']['false_alarms']} of those on the olive outfit.",
]

# the light map section, worked out again from results/map.json
maps = load("map")
m_off, m_full = maps["summary"]["off"], maps["summary"]["full"]
eight, six = m_off["rules"]["8 spots"], m_off["rules"]["6 spots"]
kept = {r["fit"].split(" (")[0]: "".join(r["map"]).count("0") for r in maps["results"]["off"]}
share = lambda part: f"{m_off[part] / m_off['changed_squares']:.0%}"
quotes += [
    f"The sample outfit keeps its song in {kept['Sample']} of the 77,",
    f"the median outfit keeps its song in {m_off['median_hold']:.0%} of the squares. {m_off['hold_under_half']} of the {m_off['outfits']} lose it in more than half, and {m_off['hold_everywhere']} keep it everywhere.",
    f"With the switch on the median is {m_full['median_hold']:.0%}, {m_full['hold_under_half']} lose it in more than half and {m_full['hold_everywhere']} keep it everywhere.",
    f"the key was different in {share('changed_key')}, the genre in {share('changed_genre')} and major or minor in {share('changed_mode')}.",
    f"of the {maps['squares_scored']} squares the warning never looks at, and {eight['shaky']} of the {m_off['outfits']} are. The old 6 reads warned about {six['caught']} of those.",
    f"catches {eight['caught']}, and warns about {eight['solid_flagged']} of the {m_off['outfits'] - eight['shaky']} steady ones.",
    f"it goes from {m_full['rules']['4 spots']['caught']} of {m_full['rules']['4 spots']['shaky']} to {m_full['rules']['8 spots']['caught']} of {m_full['rules']['8 spots']['shaky']},",
    f"now warns on {eight['flagged']} of the {m_off['outfits']} outfits with the switch off, up from {six['flagged']}.",
    f"It warned about {eight['caught']} of {eight['shaky']} shaky outfits and {eight['solid_flagged']} of the {m_off['outfits'] - eight['shaky']} others.",
]

# the second set of outfits, which the 8 reads weren't picked on
c_off, c_full = (load("map_check")["summary"][m] for m in ("off", "full"))
c8, c6 = c_off["rules"]["8 spots"], c_off["rules"]["6 spots"]
quotes += [
    f"The old 6 reads warned about {c6['caught']} of {c6['shaky']} shaky outfits there and the 8 warned about {c8['caught']}, plus {c8['solid_flagged']} of the {c_off['outfits'] - c8['shaky']} steady ones.",
    f"it went from {c_full['rules']['4 spots']['caught']} of {c_full['rules']['4 spots']['shaky']} to {c_full['rules']['8 spots']['caught']} of {c_full['rules']['8 spots']['shaky']}.",
]
missing = [q for q in quotes if q not in README]

# the table's "after" numbers. the "before" ones came from an older version of the app
for name, f in light.items():
    row = next(line for line in README.splitlines() if line.startswith("| ") and line[2:].split(" |")[0].split(" (")[0] == name)
    after = [int(cell.split(",")[1]) for cell in row.strip("| ").split("|")[1:]]
    if after != [f["flips"], f["tint_same"]]:
        missing.append(f"{row}: the results say {f['flips']} and {f['tint_same']}")

assert not missing, "\n".join(["README doesn't match results/:"] + missing)
print(f"readme matches the saved results ({len(quotes)} lines and {len(light)} table rows)")
