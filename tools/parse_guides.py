#!/usr/bin/env python3
"""Parse alulu.html (00-16) and hanett.html (17-30) into structured quest dialogues."""

import json
import os
import re
import struct
from bs4 import BeautifulSoup

ALULU_PATH = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl/guides/alulu.html"
HANETT_PATH = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl/guides/hanett.html"
UNPACKED_DIR = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl/extracted/pac_unpacked"

TUTORIAL_KEYWORDS = (
    "Gauge:",
    "Icon:",
    "Charge Time:",
    "K-Chips:",
    "Field of Vision :",
    "To walk, use",
    "Clear time",
    "Stress received",
    "Control device",
    "Psychokinesis:",
    "Telepathy:",
    "Clairvoyance:",
    "Apport:",
    "Pyrokinesis:",
    "Invisibility:",
    "Shrink:",
    "Time Leap:",
    "Mind Control:",
    "Teleportation:",
    "X-Ray:",
    "Restore:",
)


def is_jp_line(s: str) -> bool:
    jp = sum(1 for ch in s if "\u3040" <= ch <= "\u30ff" or "\u4e00" <= ch <= "\u9fff")
    return jp > max(2, len(s) * 0.25)


def parse_alulu_quests():
    with open(ALULU_PATH, "r", encoding="utf-8", errors="replace") as f:
        soup = BeautifulSoup(f.read(), "html.parser")
    faq = soup.find("div", id="faqwrap") or soup.find("div", class_="ffaq") or soup
    quests = {}
    for h in faq.find_all(["h2", "h3"]):
        ht = h.get_text(" ", strip=True)
        m = re.match(r"^(\d{2}):\s*(.+)$", ht)
        if not m:
            continue
        qnum = int(m.group(1))
        qtitle = m.group(2).strip()
        lines = []
        desc = None
        sib = h.find_next_sibling()
        in_jp_section = False
        while sib and sib.name != "h2":
            if sib.name in ("h3", "h4"):
                st = sib.get_text(" ", strip=True).lower()
                if "japanese" in st or "hiragana" in st:
                    in_jp_section = True
            elif sib.name == "p" and not in_jp_section:
                raw_lines = [ln.strip() for ln in sib.get_text("\n").split("\n") if ln.strip()]
                i = 0
                while i < len(raw_lines):
                    t = raw_lines[i]
                    # Strip leading "= " if alulu put "= Speaker: ..."
                    if t.startswith("= "):
                        t = t[2:].strip()
                    if t in ("=", "==", "–", "-", "---") or t.startswith("Map #"):
                        i += 1
                        continue
                    if t.startswith("XX") and t.endswith("XX"):
                        i += 1
                        continue
                    if t.startswith(">>"):
                        # Section header or quest title
                        i += 1
                        continue
                    if t.startswith("[Mission") or t.startswith("{"):
                        i += 1
                        continue
                    if "Japanese" in t and ("script" in t.lower() or "hiragana" in t.lower()):
                        in_jp_section = True
                        break
                    if is_jp_line(t):
                        # Only stop if it's a dialogue line in Japanese
                        i += 1
                        continue
                    if desc is None and t.startswith(">"):
                        desc = t.lstrip(">").strip()
                        i += 1
                        continue
                    if t.startswith(">"):
                        if any(k in t for k in TUTORIAL_KEYWORDS):
                            i += 1
                            continue
                        lines.append({"speaker": "SYSTEM", "text": t.lstrip(">").strip()})
                        i += 1
                        continue
                    if t.endswith(":") and len(t) <= 32:
                        spk = t[:-1].strip()
                        i += 1
                        if i < len(raw_lines) and not raw_lines[i].endswith(":"):
                            lines.append({"speaker": spk, "text": raw_lines[i]})
                            i += 1
                        continue
                    if i + 1 < len(raw_lines) and raw_lines[i + 1].startswith(":"):
                        spk = t.strip()
                        txt = raw_lines[i + 1][1:].strip()
                        lines.append({"speaker": spk, "text": txt})
                        i += 2
                        continue
                    sm = re.match(r"^([A-Za-z0-9 '\-\.\?\(\)\/]+?)\s*:\s*(.+)$", t)
                    if sm and len(sm.group(1)) <= 32:
                        lines.append({"speaker": sm.group(1).strip(), "text": sm.group(2).strip()})
                    else:
                        prev_spk = lines[-1]["speaker"] if lines else "Kusuo"
                        lines.append({"speaker": prev_spk, "text": t})
                    i += 1
            sib = sib.find_next_sibling()
        quests[qnum] = {"title": qtitle, "desc": desc, "lines": lines}
    return quests


def parse_hanett_quests():
    with open(HANETT_PATH, "r", encoding="utf-8", errors="replace") as f:
        soup = BeautifulSoup(f.read(), "html.parser")
    faq = soup.find("div", id="faqwrap") or soup.find("div", class_="ffaq") or soup
    quests = {}
    for h in faq.find_all(["h2", "h3"]):
        ht = h.get_text(" ", strip=True)
        m = re.match(r"^(\d{2}):\s*(.+)$", ht)
        if not m:
            continue
        qnum = int(m.group(1))
        qtitle = m.group(2).strip()
        lines = []
        desc = None
        sib = h.find_next_sibling()
        while sib and sib.name != "h2":
            if sib.name == "p":
                raw_lines = [ln.strip() for ln in sib.get_text("\n").split("\n") if ln.strip()]
                i = 0
                while i < len(raw_lines):
                    t = raw_lines[i]
                    if t in ("=", "==", "–", "-", "---"):
                        i += 1
                        continue
                    if t.startswith(">>"):
                        i += 1
                        if i < len(raw_lines) and desc is None:
                            desc = raw_lines[i].strip()
                            i += 1
                        continue
                    if (t.startswith("{") and t.endswith("}")) or (t.startswith("[") and t.endswith("]")):
                        i += 1
                        continue
                    if t.startswith(">"):
                        lines.append({"speaker": "SYSTEM", "text": t.lstrip(">").strip()})
                        i += 1
                        continue
                    if t.endswith(":") and len(t) <= 32:
                        spk = t[:-1].strip()
                        i += 1
                        if i < len(raw_lines):
                            lines.append({"speaker": spk, "text": raw_lines[i]})
                            i += 1
                        continue
                    if i + 1 < len(raw_lines) and raw_lines[i + 1].startswith(":"):
                        spk = t.strip()
                        txt = raw_lines[i + 1][1:].strip()
                        lines.append({"speaker": spk, "text": txt})
                        i += 2
                        continue
                    sm = re.match(r"^([A-Za-z0-9 '\-\.\?\(\)\/]+?)\s*:\s*(.+)$", t)
                    if sm and len(sm.group(1)) <= 32:
                        lines.append({"speaker": sm.group(1).strip(), "text": sm.group(2).strip()})
                    else:
                        prev_spk = lines[-1]["speaker"] if lines else "Kusuo"
                        lines.append({"speaker": prev_spk, "text": t})
                    i += 1
            sib = sib.find_next_sibling()
        quests[qnum] = {"title": qtitle, "desc": desc, "lines": lines}
    return quests


def get_ftx_counts():
    res = {}
    for q in range(31):
        p = os.path.join(UNPACKED_DIR, f"quest{q:02d}", f"talk_quest{q:02d}.ftx")
        with open(p, "rb") as f:
            d = f.read()
        count = struct.unpack_from("<I", d, 8)[0]
        tbl_off = struct.unpack_from("<I", d, 0x24)[0]
        offs = struct.unpack_from(f"<{count}i", d, tbl_off)
        res[q] = sum(1 for o in offs if o >= 0)
    return res


if __name__ == "__main__":
    a = parse_alulu_quests()
    h = parse_hanett_quests()
    all_q = {**a, **h}
    ftx_c = get_ftx_counts()
    print("Quest | Guide | FTX | Diff | Title")
    for q in sorted(all_q):
        gl = len(all_q[q]["lines"])
        fl = ftx_c.get(q, 0)
        print(f"  {q:02d}  | {gl:5d} | {fl:3d} | {gl-fl:+4d} | {all_q[q]['title']}")
