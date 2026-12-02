#!/usr/bin/env python3
"""Decode kana/punctuation of all quest FTX files and audit guide alignment."""

import os
import re
import struct
import sys
from bs4 import BeautifulSoup
from ftx import FtxFile, get_entry_speaker

UNPACKED_DIR = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl/extracted/pac_unpacked"
ALULU_PATH = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl/guides/alulu.html"
HANETT_PATH = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl/guides/hanett.html"

KANA_MAP = {}
_ROWS = [
    (0x00, "  0123456789?BCG"),
    (0x10, "HIJKO_<|\"\"…■◆○●♪"),
    (0x20, " 、。々「」ぁあぃいぅうぇえぉお"),
    (0x30, "かがきぎくぐけげこごさざしじすず"),
    (0x40, "せぜそぞただちぢっつづてでとどな"),
    (0x50, "にぬねのはばぱひびぴふぶぷへべぺ"),
    (0x60, "ほぼぽまみむめもゃやゅゆょよらり"),
    (0x70, "るれろわをんァアィイゥウェエォオ"),
    (0x80, "カガキギクグケゲコゴサザシジスズ"),
    (0x90, "セゼソゾタダチッツヅテデトドナニ"),
    (0xA0, "ヌネノハバパヒビピフブプヘベペホ"),
    (0xB0, "ボポマミムメモャヤュユョヨラリル"),
    (0xC0, "レロワヲン・ー一丁七万丈三上下不"),
]
for _base, _s in _ROWS:
    for _i, _ch in enumerate(_s):
        KANA_MAP[_base + _i] = _ch

for _idx, _ch in [
    (0x405, "！"), (0x406, "（"), (0x407, "）"), (0x408, "＋"),
    (0x409, "０"), (0x40A, "１"), (0x40B, "３"), (0x40C, "５"),
    (0x40D, "＜"), (0x40E, "＞"), (0x40F, "？"), (0x428, "～"),
]:
    KANA_MAP[_idx] = _ch
for _i, _ch in enumerate("ABCDEFGHIJKLMNOPRSTUVXZz"):
    KANA_MAP[0x410 + _i] = _ch


def decode_ftx_entry(words: list[int]) -> str:
    out = []
    j = 0
    while j < len(words):
        w = words[j]
        if (w & 0xFF00) == 0xF100:
            j += 2
            continue
        if w == 0xF00A:
            out.append("/")
        elif w >= 0xF000:
            pass
        elif w in KANA_MAP:
            out.append(KANA_MAP[w])
        else:
            out.append("□")
        j += 1
    return "".join(out)


if __name__ == "__main__":
    # Inspect Quest 00 and Quest 05 and Quest 21 to understand missing/extra lines
    for q in [0, 5]:
        p = os.path.join(UNPACKED_DIR, f"quest{q:02d}", f"talk_quest{q:02d}.ftx")
        ftx = FtxFile(open(p, "rb").read())
        print(f"=== Quest {q:02d} ({sum(1 for e in ftx.entries if e)} entries) ===")
        for i, e in enumerate(ftx.entries):
            if e is None:
                continue
            print(f"  [{i:2d}] spk={get_entry_speaker(e):3d} ctrl={[hex(w) for w in e[:3] if w>=0xf000]}: {decode_ftx_entry(e)}")
