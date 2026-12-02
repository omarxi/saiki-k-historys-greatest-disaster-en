import json
import os

BASE = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl"
IN_DIR = os.path.join(BASE, "quest_inputs")
OUT_DIR = os.path.join(BASE, "quest_translations")
os.makedirs(OUT_DIR, exist_ok=True)

SCHEMA = {
    "type": "object",
    "properties": {
        "quest": {"type": "integer"},
        "count": {"type": "integer"},
        "status": {"type": "string"},
    },
    "required": ["quest", "count", "status"],
}


def make_prompt(q: int) -> str:
    qkey = f"{q:02d}"
    in_path = os.path.join(IN_DIR, f"quest{qkey}.json")
    out_path = os.path.join(OUT_DIR, f"quest{qkey}.json")
    return f"""Align and translate Quest {qkey} for Saiki Kusuo no Psi-nan 3DS with 100% accuracy.

1. Read `{in_path}`. It contains:
   - `guide_title`: mission title
   - `ftx_entries`: list of EVERY dialogue entry in `talk_quest{qkey}.ftx`, each with `id`, `spk` (speaker ID: 1=Kusuo, 2=Nendou, 3=Kaidou, 4=Hairo, 5=Teruhashi, 6=Kuboyasu, 7=Yumehara, 8=Mera, 9=Toritsuka, 10=Saiko, 11=Aiura, 13=Kuriko, 14=Kuusuke, 15=Matsuzaki, 16=Takahashi, 17=Kuniharu, 18=Makoto, 19=Nendou's Dad/Amp, 20=Parallel Kusuo, 22=Kurumi, 25=Chouno, 26=Michael, 29=Sawakita, 30=Kokomin, 40-99=NPCs/students/elders, 100=System/Narration, -1=Telepathy/Inner thought/No portrait), and `jp_kana` (decoded Japanese kana + punctuation, with `□` for kanji and `/` for line breaks).
   - `guide_text`: the full GameFAQs English (and sometimes hiragana) translation guide for this mission.

2. Produce `{out_path}` as a JSON file with exact structure:
```json
{{
  "quest": {q},
  "title": "<clean English mission title, no leading number>",
  "desc": "<clean 1-2 sentence English mission description>",
  "entries": {{
    "<id>": "<exact English text for this entry>"
  }}
}}
```

CRITICAL RULES (ZERO MISTAKES):
- EVERY SINGLE `id` from `ftx_entries` MUST appear as a string key in `entries` (100% coverage, exact count match!).
- Use BOTH `spk` and `jp_kana` to align each entry to `guide_text` with 100% precision.
- When `guide_text` merges two game boxes into one paragraph, split them accurately to match each `ftx` entry's `jp_kana`!
- When an `ftx` entry is NOT covered in `guide_text` (e.g. extra NPC lines, repeated telepathy, alternate ending, or missing lines), translate it accurately from `jp_kana` and surrounding context into natural English matching the guide's style.
- NEVER include speaker names (`Kusuo:`, `Kuusuke:`, `Outside:`, `Inside:`, `SYSTEM:`), leading `>` symbols, map headers (`Map #1`), or translator notes (`XX...XX`) inside the dialogue text!
- Use plain ASCII punctuation (`'`, `"`, `...`, `-`, `!`, `?`, `~`). NO Japanese characters (hiragana, katakana, kanji) anywhere in `title`, `desc`, or `entries`!
- Keep each entry concise and natural (matching the length of the Japanese box, ~1-3 short sentences).

3. After writing `{out_path}`, run a quick python validation via `run_command` to verify:
   - JSON parses cleanly
   - `set(entries.keys()) == {{str(e["id"]) for e in ftx_entries}}`
   - Zero empty strings and zero Japanese characters (`\\u3040-\\u30ff`, `\\u4e00-\\u9fff`) in `title`, `desc`, or any entry!
   If anything fails validation, fix `{out_path}` before calling `finish`.
"""


# Run only missing quests in parallel batches
remaining = [q for q in range(31) if not os.path.exists(os.path.join(OUT_DIR, f"quest{q:02d}.json"))]
batches = [remaining[i : i + 5] for i in range(0, len(remaining), 5)]

for b_idx, batch in enumerate(batches, 1):
    phase(f"Batch {b_idx} (Quests {batch[0]:02d}-{batch[-1]:02d})")
    res = await parallel(
        batch,
        lambda q: agent(
            make_prompt(q),
            schema=SCHEMA,
            role=f"Align Quest {q:02d}",
            model="flash",
        ),
    )
    for r in res:
        log(f"Quest {r['quest']:02d}: {r['count']} entries -> {r['status']}")

print("ALL 31 QUESTS COMPLETE!")
