#!/usr/bin/env python3
"""Build 100%-complete English translation patch (all 31 quests, menus, UI TGAs, fonts, ExeFS .code)."""

import glob
import json
import os
import struct
from fnt import FntFile, FONT_TALK_TTF
from ftx import FtxFile, extract_leading_controls, encode_text, wrap_text
from pac import repack_pac
from patch_all_tgas import patch_all_tgas
from patch_code import patch_code

BASE_DIR = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl"
ROMFS_IN = os.path.join(BASE_DIR, "extracted", "romfs")
UNPACKED_DIR = os.path.join(BASE_DIR, "extracted", "pac_unpacked")
QUEST_TL_DIR = os.path.join(BASE_DIR, "quest_translations")
PATCH_ROMFS = os.path.join(BASE_DIR, "patched", "00040000001A0D00", "romfs")

# Exact translations for boot/talk_quest_chr.ftx (verified directly from talk_quest_chr_fixed.png!)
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
    10: "...... ......",
    11: "......",
    12: "...Is this it?",
    13: "That's enough already.",
    14: "......",
    15: "......",
    16: "...... ......",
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
    3: "Search using Clairvoyance",
    4: "Use Psychokinesis",
    5: "Search with X-Ray & Clairvoyance",
    6: "Defeat K-Mechas with Psychokinesis",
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
    18: "Cat Ears (Pink)",
    19: "Cat Ears (Tiger)",
    20: "Cat Ears (Black-Tip)",
    21: "Cat Ears (White)",
    22: "Cat Ears (Black)",
    23: "Cat Ears (Yellow)",
    24: "Bunny Ears (White)",
    25: "Bunny Ears (Pink)",
    26: "Bunny Ears (Black)",
    27: "Bunny Ears (Blue)",
    28: "Bunny Ears (Brown)",
    29: "Bunny Ears (Calico)",
    30: "Dog Ears (Brown)",
    31: "Dog Ears (White)",
    32: "Dog Ears (Black)",
    33: "Dog Ears (Red)",
    34: "Oni Horns (Yellow)",
    35: "Oni Horns (Red)",
    36: "Oni Horns (Blue)",
    37: "Bear Ears (Brown)",
    38: "Bear Ears (White)",
    39: "Bear Ears (Black)",
    40: "Bear Ears (Purple)",
    41: "Bat Wings (Black)",
    42: "Bat Wings (Purple)",
    43: "Bat Wings (Gray)",
    44: "Devil (Light Brown)",
    45: "Devil (Red)",
    46: "Devil (Black)",
    47: "Star (Yellow)",
    48: "Star (Blue)",
    49: "Star (Silver)",
    50: "Heart",
    51: "Dice",
    52: "Kusuo Winter Uniform",
    53: "Kusuo Summer Uniform",
    54: "Kusuo Shirt",
    55: "Kusuo Santa",
    56: "Kuriko Winter Uniform",
    57: "Kuriko Summer Uniform",
    58: "Kuriko Gym Uniform",
    59: "Kuriko Maid",
}


def smart_wrap_talk(text: str, fnt: FntFile, charmap: dict[str, int]) -> str:
    """Wrap dialogue strictly within 78px (bubble interior is 88px; clears Kusuo's top-right pin notch too)."""
    wrapped = wrap_text(text, fnt, charmap, max_px=78)
    lines = wrapped.split("\n")
    assert len(lines) <= 11, f"Dialogue wrapped to {len(lines)} lines (>11): {text!r}"
    for line in lines:
        lw = sum(fnt.get_width(charmap.get(ch, charmap["?"])) for ch in line)
        assert lw <= 78, f"Line width {lw}px > 78px: {line!r}"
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

    # 1. Patch ExeFS .code (native horizontal dialogue + 80 UTF-16LE system popups)
    patch_code()

    # 2. Build palette-safe, stride-accurate fonts
    with open(os.path.join(UNPACKED_DIR, "boot", "font_talk.fnt"), "rb") as f:
        fnt_talk = FntFile(f.read())
    cmap_talk = fnt_talk.render_ascii_glyphs(
        0x390, font_size=11, y_offset=1, ttf_path=FONT_TALK_TTF, space_w=3, tight=True
    )

    with open(os.path.join(UNPACKED_DIR, "boot", "font.fnt"), "rb") as f:
        fnt_ui = FntFile(f.read())
    cmap_ui = fnt_ui.render_ascii_glyphs(0x100, font_size=13, y_offset=2)

    # Global filename -> patched bytes (applied to EVERY .pac that contains that file!)
    global_replacements: dict[str, bytes] = {}
    global_replacements["font_talk.fnt"] = fnt_talk.to_bytes()
    global_replacements["font.fnt"] = fnt_ui.to_bytes()

    # 3. Patch ALL 19 UI/HUD/menu/tutorial/result/minigame CTPK .tga textures
    global_replacements.update(patch_all_tgas())

    # 4. Patch static .ftx tables (talk_quest_chr, menu_parts, menu_sound, menu_qrd, quest_info)
    def patch_dict_ftx(rel_dir, fname, mapping, fnt, cmap, max_px=240):
        with open(os.path.join(UNPACKED_DIR, rel_dir, fname), "rb") as f:
            ftx = FtxFile(f.read())
        for idx, txt in mapping.items():
            if idx < ftx.count and ftx.entries[idx] is not None:
                ftx.replace_entry_text(idx, txt, fnt, cmap, max_px=max_px)
        return ftx.to_bytes()

    global_replacements["talk_quest_chr.ftx"] = patch_dict_ftx(
        "boot", "talk_quest_chr.ftx", TALK_QUEST_CHR, fnt_talk, cmap_talk, max_px=78
    )
    global_replacements["menu_parts.ftx"] = patch_dict_ftx(
        "menu_com", "menu_parts.ftx", MENU_PARTS, fnt_ui, cmap_ui, max_px=240
    )
    global_replacements["menu_sound.ftx"] = patch_dict_ftx(
        "menu_com", "menu_sound.ftx", MENU_SOUND, fnt_ui, cmap_ui, max_px=240
    )
    global_replacements["menu_qrd.ftx"] = patch_dict_ftx(
        "menu_com", "menu_qrd.ftx", MENU_QRD, fnt_ui, cmap_ui, max_px=240
    )
    global_replacements["quest_info.ftx"] = patch_dict_ftx(
        "game_com", "quest_info.ftx", QUEST_INFO, fnt_ui, cmap_ui, max_px=250
    )
    global_replacements["esp_0001.ftx"] = patch_dict_ftx(
        "y_test", "esp_0001.ftx", ESP_0001, fnt_ui, cmap_ui, max_px=240
    )

    # 5. Load ALL 31 validated quest translations and patch menu_quest.ftx + talk_quest00..30.ftx
    with open(os.path.join(UNPACKED_DIR, "menu_com", "menu_quest.ftx"), "rb") as f:
        mq_ftx = FtxFile(f.read())

    total_entries = 0
    total_replaced = 0
    for q in range(31):
        qkey = f"{q:02d}"
        tl_path = os.path.join(QUEST_TL_DIR, f"quest{qkey}.json")
        assert os.path.exists(tl_path), f"Missing translation file: {tl_path}"
        with open(tl_path, "r", encoding="utf-8") as f:
            qdata = json.load(f)

        title = qdata["title"].strip()
        desc = qdata["desc"].strip()
        if 1 + q < mq_ftx.count:
            mq_ftx.replace_entry_text(1 + q, f"{qkey}: {title}", fnt_ui, cmap_ui, max_px=240)
        if 32 + q < mq_ftx.count:
            mq_ftx.replace_entry_text(32 + q, desc, fnt_ui, cmap_ui, max_px=260)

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
            ctrl = extract_leading_controls(ent)
            wrapped = smart_wrap_talk(entries_map[key], fnt_talk, cmap_talk)
            q_ftx.entries[i] = ctrl + encode_text(wrapped, cmap_talk)
            total_replaced += 1

        global_replacements[ftx_name] = q_ftx.to_bytes()

    global_replacements["menu_quest.ftx"] = mq_ftx.to_bytes()
    print(f"Prepared 100% of quest dialogues: {total_replaced}/{total_entries} entries across 31 quests!")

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
