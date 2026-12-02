#!/usr/bin/env python3
"""Prepare clean per-quest input JSON files combining decoded FTX Japanese and full GameFAQs guide sections."""

import json
import os
import re
from bs4 import BeautifulSoup
from audit_alignment import decode_ftx_entry
from ftx import FtxFile, get_entry_speaker

BASE_DIR = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl"
UNPACKED_DIR = os.path.join(BASE_DIR, "extracted", "pac_unpacked")
ALULU_PATH = os.path.join(BASE_DIR, "guides", "alulu.html")
HANETT_PATH = os.path.join(BASE_DIR, "guides", "hanett.html")
OUT_DIR = os.path.join(BASE_DIR, "quest_inputs")


def extract_guide_sections(html_path: str) -> dict[str, tuple[str, str]]:
    with open(html_path, "r", encoding="utf-8", errors="replace") as f:
        soup = BeautifulSoup(f.read(), "html.parser")
    faq = soup.find("div", id="faqwrap") or soup.find("div", class_="ffaq") or soup
    sections = {}
    for h in faq.find_all(["h2", "h3"]):
        ht = h.get_text(" ", strip=True)
        m = re.match(r"^(\d{2}):\s*(.+)$", ht)
        key = None
        title = None
        if m:
            key = m.group(1)
            title = m.group(2).strip()
        elif ht.startswith("Extra 1:"):
            key = "extra1"
            title = ht
        if key is None:
            continue
        chunks = []
        sib = h.find_next_sibling()
        while sib and sib.name != "h2":
            t = sib.get_text("\n", strip=True)
            if t:
                chunks.append(t)
            sib = sib.find_next_sibling()
        sections[key] = (title, "\n\n".join(chunks))
    return sections


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    alulu = extract_guide_sections(ALULU_PATH)
    hanett = extract_guide_sections(HANETT_PATH)

    for q in range(31):
        qkey = f"{q:02d}"
        p = os.path.join(UNPACKED_DIR, f"quest{qkey}", f"talk_quest{qkey}.ftx")
        ftx = FtxFile(open(p, "rb").read())

        entries = []
        for i, e in enumerate(ftx.entries):
            if e is None:
                continue
            entries.append(
                {
                    "id": i,
                    "spk": get_entry_speaker(e),
                    "jp_kana": decode_ftx_entry(e),
                }
            )

        if q <= 16:
            title, gtext = alulu[qkey]
            if q == 0 and "extra1" in hanett:
                gtext += "\n\n=== GAME OVER SEQUENCE (from hanett) ===\n" + hanett["extra1"][1]
        else:
            title, gtext = hanett[qkey]

        data = {
            "quest": q,
            "guide_title": title,
            "ftx_count": len(entries),
            "ftx_entries": entries,
            "guide_text": gtext,
        }
        out_path = os.path.join(OUT_DIR, f"quest{qkey}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"Prepared quest{qkey}.json: {len(entries):3d} entries, guide={len(gtext):6d} chars | {title}")


if __name__ == "__main__":
    main()
