#!/usr/bin/env python3
"""Build 100%-complete English translation patch (all 31 quests, menus, UI TGAs, fonts, ExeFS .code)."""

import glob
import json
import os
import struct
from fnt import FntFile, FONT_TALK_TTF
from ftx import FtxFile, extract_leading_controls, encode_text, wrap_text, strip_tags
from pac import repack_pac
from patch_all_tgas import patch_all_tgas
from patch_code import patch_code

BASE_DIR = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl"
ROMFS_IN = os.path.join(BASE_DIR, "extracted", "romfs")
UNPACKED_DIR = os.path.join(BASE_DIR, "extracted", "pac_unpacked")
QUEST_TL_DIR = os.path.join(BASE_DIR, "quest_translations")
PATCH_ROMFS = os.path.join(BASE_DIR, "patched", "00040000001A0D00", "romfs")

# Exact translations for boot/talk_quest_chr.ftx (verified directly from talk_quest_chr_fixed.png!)
# Entries 10 and 16 originally use 0xF241..0xF361 Telepathy scratch-off over "..." / "...".
TALK_QUEST_CHR = {
    1: "Alright.",
    2: "...Is this it?",
    3: "That should be enough.",
    4: "That's enough already.",
    5: "Not bad.",
    6: "Sweets?!",
    7: "Coffee jelly?!",
    8: "......",
    9: "......",
    10: "[[...]]\n[[...]]",
    11: "......",
    12: "...Is this it?",
    13: "That's enough already.",
    14: "......",
    15: "......",
    16: "[[...]]\n[[...]]",
    17: "......",
    18: "...Is this it?",
    19: "That's enough already.",
    20: "Not bad.",
    21: "Sweets?!",
    22: "Coffee jelly?!",
    23: "Nobody's here.",
    24: "~♪ ~♪",
    25: "A bath... nice.",
    26: "~♪ ~♪",
    27: "Pretty nice room.",
    28: "Success.",
    29: "Just trash.",
    30: "Success.",
    31: "*Rustle rustle...*",
    32: "Darn it! It's him!!",
}

QUEST_INFO = {
    1: "Find the destination",
    2: "Use Telepathy to investigate",
    3: "Search using X-Ray",
    4: "Use Psychokinesis",
    5: "Use Clairvoyance & X-Ray",
    6: "Defeat K-Mechas: Psychokinesis",
    7: "Defeat the Kugutsu",
    8: "Defeat K-Mechas & Kugutsu",
    9: "Defeat the Boss Kugutsu",
    10: "Defeat the other Saiki",
    11: "Try out various things",
    12: "Try out various things",
    13: "Try out various things",
    14: "Try out various things",
    15: "Try out various things",
    16: "Try out various things",
}

MENU_QRD = {
    1: "This QR Code has already been used.",
    2: "This QR Code is not for\nthis game.",
}

ESP_0001 = {
    1: "Creating room...",
    2: "Please wait...",
    3: "Please wait...",
    4: "Cannot use Download Play with\nan older system version.",
    5: "Resume communication?",
    6: "Allow this player to join?",
    7: "End communication and return\nto the menu?",
    8: "Start Download Play with the\ncurrent members?",
    9: "Start broadcasting?",
    10: "Select the players to join.",
    11: "Waiting for players to join...",
    12: "Once players are ready,\npress X to broadcast.",
    13: "Press the HOME Button\nto exit.",
    14: "Quit this test?",
    15: "A participant disconnected.",
    16: "Finished.\nPress HOME to return to HOME.",
    17: "The host ended Download Play.\nPress the HOME Button to\nreturn to the HOME Menu.",
    18: "Start connecting?",
}

MENU_SOUND = {
    1: "??????????",
    2: "Kusuo's Room",
    3: "Title",
    4: "Hidariwakibara Town",
    5: "PK Academy",
    6: "Okinawa",
    7: "London",
    8: "Forest",
    9: "Green Park",
    10: "Underground Dungeon",
    11: "Demo: Normal",
    12: "Demo: Cheerful",
    13: "Demo: Tense",
    14: "Kuusuke's Scheme 1",
    15: "Kuusuke's Scheme 2",
    16: "Kuusuke's Scheme: Battle!",
    17: "Ending",
    18: "Stage Clear",
    19: "Game Over",
}

# Concise device & outfit names strictly fitting within the original 70px Fashion list slot (NotoSans-Condensed 12px)
MENU_PARTS = {
    1: "????",
    2: "Pink",
    3: "White",
    4: "Black",
    5: "Red",
    6: "Blue",
    7: "Green",
    8: "Yellow",
    9: "Prism",
    10: "Striped",
    11: "Chrome",
    12: "Big Pink",
    13: "Big Yellow",
    14: "Big Marble",
    15: "Big Striped",
    16: "Big Rainbow",
    17: "Long Pink",
    18: "Cat (Pink)",
    19: "Cat (Tiger)",
    20: "Cat (BlkTip)",
    21: "Cat (White)",
    22: "Cat (Black)",
    23: "Cat (Yellow)",
    24: "Bunny (Wht)",
    25: "Bunny (Pnk)",
    26: "Bunny (Blk)",
    27: "Bunny (Blu)",
    28: "Bunny (Brn)",
    29: "Bunny (Cal)",
    30: "Dog (Brown)",
    31: "Dog (White)",
    32: "Dog (Black)",
    33: "Dog (Red)",
    34: "Oni (Yellow)",
    35: "Oni (Red)",
    36: "Oni (Blue)",
    37: "Bear (Brn)",
    38: "Bear (Wht)",
    39: "Bear (Blk)",
    40: "Bear (Purp)",
    41: "Bat (Black)",
    42: "Bat (Purple)",
    43: "Bat (Gray)",
    44: "Devil (Tan)",
    45: "Devil (Red)",
    46: "Devil (Blk)",
    47: "Star (Yel)",
    48: "Star (Blue)",
    49: "Star (Silv)",
    50: "Heart",
    51: "Dice",
    52: "Kusuo Winter",
    53: "Kusuo Summer",
    54: "Kusuo Shirt",
    55: "Kusuo Santa",
    56: "Kuriko Winter",
    57: "Kuriko Summer",
    58: "Kuriko Gym",
    59: "Kuriko Maid",
}


def smart_wrap_talk(text: str, fnt: FntFile, charmap: dict[str, int], max_px: int = 78) -> str:
    """Wrap dialogue strictly within max_px (78px for wide bubbles, 66px for narrow 0xF102 bottom-left green bubble)."""
    wrapped = wrap_text(text, fnt, charmap, max_px=max_px, char_spacing=-1.0)
    lines = wrapped.split("\n")
    assert len(lines) <= 11, f"Dialogue wrapped to {len(lines)} lines (>11): {text!r}"
    for line in lines:
        plain = strip_tags(line)
        lw = sum(fnt.get_width(charmap.get(ch, charmap["?"])) for ch in plain)
        assert lw <= max_px, f"Line width {lw}px > {max_px}px: {line!r}"
    return wrapped


def list_pac_inner_names(pac_path: str) -> set[str]:
    with open(pac_path, "rb") as f:
        data = f.read()
    magic, ver, hdr_sz, ent_sz, count, total_sz = struct.unpack_from("<4sIIIII", data, 0)
    names = set()
    for i in range(count):
        off, sz, unk, ts, name_off = struct.unpack_from("<IIIII", data, hdr_sz + i * ent_sz)
        end_name = data.index(b"\x00", name_off)
        names.add(data[name_off:end_name].decode("utf-8", errors="replace"))
    return names


def main():
    os.makedirs(PATCH_ROMFS, exist_ok=True)

    # 1. Patch ExeFS .code (native horizontal dialogue + scratch-off/red CFont::Draw + 103 UTF-16LE UI popups)
    patch_code()

    # 2. Build palette-safe, stride-accurate fonts
    with open(os.path.join(UNPACKED_DIR, "boot", "font_talk.fnt"), "rb") as f:
        fnt_talk = FntFile(f.read())
    cmap_talk = fnt_talk.render_ascii_glyphs(
        0x390, font_size=11, y_offset=1, ttf_path=FONT_TALK_TTF, space_w=3, tight=True
    )

    # Use crisp NotoSans-Condensed 12px for boot/font.fnt so menu_quest, menu_parts, menu_sound & quest_info never overflow!
    with open(os.path.join(UNPACKED_DIR, "boot", "font.fnt"), "rb") as f:
        fnt_ui = FntFile(f.read())
    cmap_ui = fnt_ui.render_ascii_glyphs(
        0x100, font_size=12, y_offset=2, ttf_path=FONT_TALK_TTF, space_w=3, tight=True
    )

    # Global filename -> patched bytes (applied to EVERY .pac that contains that file!)
    global_replacements: dict[str, bytes] = {}
    global_replacements["font_talk.fnt"] = fnt_talk.to_bytes()
    global_replacements["font.fnt"] = fnt_ui.to_bytes()

    # 3. Patch ALL 52 UI/HUD/menu/tutorial/result/minigame CTPK .tga textures
    global_replacements.update(patch_all_tgas())

    def count_glyphs(words: list[int]) -> int:
        g = 0
        j = 0
        while j < len(words):
            w = words[j]
            if w >= 0xF000:
                j += 2 if (w & 0xFF00) in (0xF100, 0xF200) else 1
            else:
                g += 1
                j += 1
        return g

    # 4. Patch static .ftx tables (talk_quest_chr, menu_parts, menu_sound, menu_qrd, quest_info, esp_0001)
    def patch_dict_ftx(rel_dir, fname, mapping, fnt, cmap, max_px=240, char_spacing=-2.0, max_lines=None, max_glyphs=120):
        with open(os.path.join(UNPACKED_DIR, rel_dir, fname), "rb") as f:
            ftx = FtxFile(f.read())
        for idx, txt in mapping.items():
            if idx < ftx.count and ftx.entries[idx] is not None:
                ftx.replace_entry_text(idx, txt, fnt, cmap, max_px=max_px, char_spacing=char_spacing)
                if max_lines is not None:
                    nl = ftx.entries[idx].count(0xF00A) + 1
                    assert nl <= max_lines, f"{fname}[{idx}] wrapped to {nl} lines (> {max_lines}): {txt!r}"
                gc = count_glyphs(ftx.entries[idx])
                assert gc <= max_glyphs, f"{fname}[{idx}] has {gc} glyphs (> {max_glyphs}): {txt!r}"
        return ftx.to_bytes()

    # talk_quest_chr.ftx mixes 0xF101 (wide 78px) and 0xF102 (narrow 66px bottom-left green bubble)
    with open(os.path.join(UNPACKED_DIR, "boot", "talk_quest_chr.ftx"), "rb") as f:
        tqc_ftx = FtxFile(f.read())
    for idx, txt in TALK_QUEST_CHR.items():
        if idx < tqc_ftx.count and tqc_ftx.entries[idx] is not None:
            ctrl = extract_leading_controls(tqc_ftx.entries[idx])
            mp = 66 if 0xF102 in ctrl else 78
            wrapped = smart_wrap_talk(txt, fnt_talk, cmap_talk, max_px=mp)
            encoded = encode_text(wrapped, cmap_talk)
            assert count_glyphs(encoded) <= 120, f"talk_quest_chr[{idx}] > 120 glyphs"
            tqc_ftx.entries[idx] = ctrl + encoded
    global_replacements["talk_quest_chr.ftx"] = tqc_ftx.to_bytes()
    global_replacements["menu_parts.ftx"] = patch_dict_ftx(
        "menu_com", "menu_parts.ftx", MENU_PARTS, fnt_ui, cmap_ui, max_px=74, char_spacing=-2.0, max_lines=1, max_glyphs=120
    )
    global_replacements["menu_sound.ftx"] = patch_dict_ftx(
        "menu_com", "menu_sound.ftx", MENU_SOUND, fnt_ui, cmap_ui, max_px=140, char_spacing=-2.0, max_lines=1, max_glyphs=120
    )
    global_replacements["menu_qrd.ftx"] = patch_dict_ftx(
        "menu_com", "menu_qrd.ftx", MENU_QRD, fnt_ui, cmap_ui, max_px=240, char_spacing=-2.0, max_glyphs=120
    )
    global_replacements["quest_info.ftx"] = patch_dict_ftx(
        "game_com", "quest_info.ftx", QUEST_INFO, fnt_ui, cmap_ui, max_px=238, char_spacing=-2.0, max_lines=1, max_glyphs=30
    )
    global_replacements["esp_0001.ftx"] = patch_dict_ftx(
        "y_test", "esp_0001.ftx", ESP_0001, fnt_ui, cmap_ui, max_px=252, char_spacing=-2.0, max_lines=4, max_glyphs=120
    )

    # 5. Load ALL 31 validated quest translations and patch menu_quest.ftx + talk_quest00..30.ftx
    # menu_quest.ftx exact layout (verified from original JP font.fnt render):
    #   [1]     = locked mission title ("??????????")
    #   [2..31] = Story Mode Mission 01..30 titles (1 line <= 182px; mission number sprite drawn separately)
    #   [32]    = locked mission description ("??????????")
    #   [33..62]= Story Mode Mission 01..30 descriptions (<= 4 lines @ 252px AND <= 120 glyphs to fit 128-glyph CFont buffer!)
    with open(os.path.join(UNPACKED_DIR, "menu_com", "menu_quest.ftx"), "rb") as f:
        mq_ftx = FtxFile(f.read())
    mq_ftx.replace_entry_text(1, "??????????", fnt_ui, cmap_ui, max_px=182, char_spacing=-2.0)
    mq_ftx.replace_entry_text(32, "??????????", fnt_ui, cmap_ui, max_px=252, char_spacing=-2.0)

    total_entries = 0
    total_replaced = 0
    total_scratch = 0
    total_red = 0
    for q in range(31):
        qkey = f"{q:02d}"
        tl_path = os.path.join(QUEST_TL_DIR, f"quest{qkey}.json")
        assert os.path.exists(tl_path), f"Missing translation file: {tl_path}"
        with open(tl_path, "r", encoding="utf-8") as f:
            qdata = json.load(f)

        if 1 <= q <= 30:
            title = qdata["title"].strip()
            desc = qdata["desc"].strip()
            mq_ftx.replace_entry_text(1 + q, title, fnt_ui, cmap_ui, max_px=182, char_spacing=-2.0)
            assert mq_ftx.entries[1 + q].count(0xF00A) == 0, f"Quest {qkey} title wrapped >1 line: {title!r}"
            assert count_glyphs(mq_ftx.entries[1 + q]) <= 120, f"Quest {qkey} title > 120 glyphs!"
            mq_ftx.replace_entry_text(32 + q, desc, fnt_ui, cmap_ui, max_px=252, char_spacing=-2.0)
            assert mq_ftx.entries[32 + q].count(0xF00A) <= 3, f"Quest {qkey} desc wrapped >4 lines: {desc!r}"
            assert count_glyphs(mq_ftx.entries[32 + q]) <= 120, f"Quest {qkey} desc > 120 glyphs (CFont 128-glyph buffer)!"

        ftx_name = f"talk_quest{qkey}.ftx"
        with open(os.path.join(UNPACKED_DIR, f"quest{qkey}", ftx_name), "rb") as f:
            q_ftx = FtxFile(f.read())

        entries_map = qdata["entries"]
        for i, ent in enumerate(q_ftx.entries):
            if ent is None:
                continue
            total_entries += 1
            key = str(i)
            assert key in entries_map, f"Missing entry {key} in quest{qkey}.json!"
            orig_has_s = any(w in (0xF241, 0xF242, 0xF243) for w in ent)
            orig_has_r = 0xF25A in ent
            ctrl = extract_leading_controls(ent)
            assert not any((w & 0xFF00) in (0xF200, 0xF300) for w in ctrl), f"Bad ctrl Q{qkey}[{i}]"
            # 0xF102 renders in the narrower bottom-left green bubble (r1==3, interior 71.6..73.1px -> wrap at 66px)
            mp = 66 if 0xF102 in ctrl else 78
            wrapped = smart_wrap_talk(entries_map[key], fnt_talk, cmap_talk, max_px=mp)
            encoded = encode_text(wrapped, cmap_talk)
            assert count_glyphs(encoded) <= 120, f"Q{qkey}[{i}] has >120 glyphs (CFont 128-glyph buffer): {entries_map[key]!r}"
            assert (0xF241 in encoded) == orig_has_s, f"Scratch tag mismatch Q{qkey}[{i}]"
            assert (0xF25A in encoded) == orig_has_r, f"Red tag mismatch Q{qkey}[{i}]"
            if orig_has_s:
                total_scratch += 1
            if orig_has_r:
                total_red += 1
            q_ftx.entries[i] = ctrl + encoded
            total_replaced += 1

        global_replacements[ftx_name] = q_ftx.to_bytes()

    global_replacements["menu_quest.ftx"] = mq_ftx.to_bytes()
    print(
        f"Prepared 100% of quest dialogues: {total_replaced}/{total_entries} entries across 31 quests "
        f"({total_scratch} Telepathy scratch-off, {total_red} red-highlight)!"
    )

    # 6. Repack EVERY .pac archive in RomFS that contains ANY patched file (handles ALL duplicates automatically!)
    repacked_count = 0
    for pac_path in sorted(glob.glob(os.path.join(ROMFS_IN, "*.pac"))):
        pac_name = os.path.basename(pac_path)
        inner = list_pac_inner_names(pac_path)
        matched = {k: global_replacements[k] for k in inner if k in global_replacements}
        if matched:
            out_pac = os.path.join(PATCH_ROMFS, pac_name)
            repack_pac(pac_path, matched, out_pac)
            repacked_count += 1
            print(f"  Repacked {pac_name:18s}: {sorted(matched.keys())}")

    print(f"\nRepacked {repacked_count} .pac archives (zero duplicate files missed!)")


if __name__ == "__main__":
    main()
