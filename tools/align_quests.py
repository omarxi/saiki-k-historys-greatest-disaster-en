#!/usr/bin/env python3
"""Align parsed GameFAQs guide lines to talk_questXX.ftx entries via speaker-sequence DP."""

import json
import os
import sys
from ftx import FtxFile, get_entry_speaker
from parse_guides import parse_alulu_quests, parse_hanett_quests

UNPACKED_DIR = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl/extracted/pac_unpacked"
OUT_JSON = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl/aligned_quests.json"

# Canonical speaker name -> FTX speaker ID (or "NPC" / "INNER")
SPEAKER_MAP = {
    "kusuo": 1,
    "saiki": 1,
    "kusuo (parallel)": 20,
    "parallel kusuo": 20,
    "nendou": 2,
    "kaidou": 3,
    "hairo": 4,
    "teruhashi": 5,
    "kuboyasu": 6,
    "yumehara": 7,
    "mera": 8,
    "kugutsu mera": 8,
    "toritsuka": 9,
    "saiko": 10,
    "aiura": 11,
    "kuriko": 13,
    "kuusuke": 14,
    "matsuzaki": 15,
    "takahashi": 16,
    "kuniharu": 17,
    "makoto": 18,
    "amp": 19,
    "kurumi": 22,
    "chouno": 25,
    "michael": 26,
    "sawakita": 29,
    "makino": 30,
    "kokomins member": 30,
    "kokomin member": 30,
    "system": 100,
    "inside": -1,
    "outside": "NPC",
    "x-ray vision": -1,
    "telepathy": -1,
}


def norm_speaker(name: str):
    low = name.strip().lower()
    if low in SPEAKER_MAP:
        return SPEAKER_MAP[low]
    for k, v in SPEAKER_MAP.items():
        if k in low:
            return v
    return "NPC"


def score_pair(ftx_spk: int, guide_spk) -> int:
    if ftx_spk == guide_spk:
        return 10
    if ftx_spk == -1:
        # No portrait tag: used for Kusuo inner thoughts, telepathy Inside, and system messages
        return 6 if guide_spk in (1, -1, 100, "NPC") else 3
    if 40 <= ftx_spk <= 99 and guide_spk in ("NPC", -1):
        return 6
    if 1 <= ftx_spk <= 39 and guide_spk == "NPC":
        return 2
    return -1


def align_quest(ftx_spks: list[int], guide_lines: list[dict]):
    n = len(ftx_spks)
    m = len(guide_lines)
    g_spks = [norm_speaker(ln["speaker"]) for ln in guide_lines]

    # DP: dp[i][j] = best score aligning ftx_spks[:i] with g_spks[:j]
    # Moves: (1,1) match, (1,0) skip ftx, (0,1) skip guide
    NEG = -10**9
    dp = [[NEG] * (m + 1) for _ in range(n + 1)]
    bt = [[0] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0
    for i in range(1, n + 1):
        dp[i][0] = dp[i - 1][0] - 2
        bt[i][0] = 1
    for j in range(1, m + 1):
        dp[0][j] = dp[0][j - 1] - 1
        bt[0][j] = 2

    for i in range(1, n + 1):
        fs = ftx_spks[i - 1]
        row = dp[i]
        prow = dp[i - 1]
        brow = bt[i]
        for j in range(1, m + 1):
            sc = score_pair(fs, g_spks[j - 1])
            v_match = prow[j - 1] + sc
            v_skip_f = prow[j] - 2
            v_skip_g = row[j - 1] - 1
            if v_match >= v_skip_f and v_match >= v_skip_g:
                row[j] = v_match
                brow[j] = 0
            elif v_skip_f >= v_skip_g:
                row[j] = v_skip_f
                brow[j] = 1
            else:
                row[j] = v_skip_g
                brow[j] = 2

    # Backtrack
    mapping = [None] * n
    i, j = n, m
    while i > 0 or j > 0:
        b = bt[i][j]
        if b == 0:
            mapping[i - 1] = guide_lines[j - 1]["text"]
            i -= 1
            j -= 1
        elif b == 1:
            i -= 1
        else:
            j -= 1
    return mapping


def main():
    a = parse_alulu_quests()
    h = parse_hanett_quests()
    all_q = {**a, **h}

    results = {}
    total_ftx = 0
    total_matched = 0

    for q in range(31):
        p = os.path.join(UNPACKED_DIR, f"quest{q:02d}", f"talk_quest{q:02d}.ftx")
        with open(p, "rb") as f:
            ftx = FtxFile(f.read())

        idx_list = [i for i, e in enumerate(ftx.entries) if e is not None]
        ftx_spks = [get_entry_speaker(ftx.entries[i]) for i in idx_list]
        guide_lines = all_q[q]["lines"]

        mapping = align_quest(ftx_spks, guide_lines)
        matched = sum(1 for x in mapping if x is not None)
        total_ftx += len(idx_list)
        total_matched += matched
        print(f"Quest {q:02d}: matched {matched:3d} / {len(idx_list):3d} (guide had {len(guide_lines):3d})")

        results[str(q)] = {
            "title": all_q[q]["title"],
            "desc": all_q[q]["desc"],
            "entries": {str(idx_list[k]): mapping[k] for k in range(len(idx_list)) if mapping[k] is not None},
        }

    print(f"\nTOTAL: matched {total_matched} / {total_ftx} ({100*total_matched/total_ftx:.1f}%)")
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"Saved {OUT_JSON}")


if __name__ == "__main__":
    main()
