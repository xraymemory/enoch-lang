"""Development parity check; the bootstrap compiler uses its own Enoch table."""

import json
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[1]


def test_spell_table():
    rows = json.loads(subprocess.check_output([ROOT / "bin/enoch", "spells", "--json"]))
    source = (ROOT / "bootstrap/frontspell.en").read_text(encoding="utf-8")
    table = re.search(r'spec frontSpellTable\(\)s\{\s*"([^"]*)"\s*\}', source)
    assert table and table[1].endswith(" ")
    actual = []
    glyphs = set()
    for row in table[1][:-1].split(" "):
        m = re.fullmatch(r"([^\x00-\x7f])([^\x00-\x7f]?)([0-6])([!-~]+)", row)
        assert m, f"invalid row: {row!r}"
        alchemy, short, arity, english = m.groups()
        for glyph in alchemy + short:
            assert glyph not in glyphs, f"duplicate glyph: {glyph}"
            glyphs.add(glyph)
        actual.append(dict(English=english, Spell=short or english, Alchemy=alchemy, Arity=int(arity)))
    assert actual == sorted(rows, key=lambda entry: entry["Alchemy"])
    print(f"Matched {len(rows)} primitives and {len(glyphs)} glyphs including prefix arities")


if __name__ == "__main__":
    test_spell_table()
