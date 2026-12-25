#!/usr/bin/env python3
"""Translate ALL 43 Japanese UI/menu/HUD/result/tutorial/minigame/lobby CTPK (.tga) textures
using EXACT .spr UV rectangles with strict per-box clipping and condensed-bold fallback."""

import os
from PIL import Image, ImageDraw, ImageFont
from ctpk import decode_ctpk, encode_ctpk

FONT_BOLD = "/usr/share/fonts/google-droid-sans-fonts/DroidSans-Bold.ttf"
FONT_COND_BOLD = "/usr/share/fonts/google-noto/NotoSans-CondensedBold.ttf"
UNPACKED_DIR = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl/extracted/pac_unpacked"
PREVIEW_DIR = "/home/omar/.gemini/antigravity/brain/8227f81a-6160-4922-b01f-c46877880bba/scratch/all_tgas_patched"


def replace_label(
    img: Image.Image,
    box: tuple[int, int, int, int],
    text: str,
    fill=(255, 255, 255, 255),
    outline=(0, 0, 0, 255),
    stroke_w: int = 2,
    align: str = "left",
    bg_fill=(0, 0, 0, 0),
    clear_box: tuple[int, int, int, int] | None = None,
    max_font: int | None = None,
):
    """Clear clear_box (or box) and render text strictly clipped inside box (zero bleed into adjacent UV sprites)."""
    cx1, cy1, cx2, cy2 = clear_box if clear_box is not None else box
    img.paste(bg_fill, (cx1, cy1, cx2, cy2))

    x1, y1, x2, y2 = box
    bw, bh = x2 - x1, y2 - y1
    if bw <= 0 or bh <= 0:
        return

    # Auto-clamp stroke width for very small boxes (h <= 14 -> max stroke 1)
    sw = min(stroke_w, 1) if bh <= 14 else stroke_w

    # Try DroidSans-Bold first; if font shrinks below ~65% of box height, try NotoSans-CondensedBold to stay tall & crisp!
    dummy = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    dtmp = ImageDraw.Draw(dummy)

    def best_fit(ttf_path: str):
        max_sz = min(bh, max_font if max_font is not None else 48)
        for sz in range(max_sz, 6, -1):
            f = ImageFont.truetype(ttf_path, sz)
            bb = dtmp.multiline_textbbox((0, 0), text, font=f, stroke_width=sw, spacing=1)
            tw = bb[2] - bb[0]
            th = bb[3] - bb[1]
            if tw <= bw - 2 and th <= bh - 1:
                return sz, f, bb
        f = ImageFont.truetype(ttf_path, 7)
        bb = dtmp.multiline_textbbox((0, 0), text, font=f, stroke_width=sw, spacing=1)
        return 7, f, bb

    sz_reg, f_reg, bb_reg = best_fit(FONT_BOLD)
    sz_cond, f_cond, bb_cond = best_fit(FONT_COND_BOLD)
    if max_font is not None or sz_cond > sz_reg + 1 or (sz_reg <= 9 and sz_cond >= sz_reg):
        best_font, bbox = f_cond, bb_cond
    else:
        best_font, bbox = f_reg, bb_reg

    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    if align == "center":
        tx = (bw - tw) // 2 - bbox[0]
    elif align == "right":
        tx = bw - tw - 1 - bbox[0]
    else:
        tx = 1 - bbox[0]
    ty = (bh - th) // 2 - bbox[1]

    # Render onto isolated (bw, bh) canvas so strokes NEVER bleed outside the exact UV box!
    tile = Image.new("RGBA", (bw, bh), bg_fill)
    draw = ImageDraw.Draw(tile)
    draw.multiline_text(
        (tx, ty),
        text,
        font=best_font,
        fill=fill,
        stroke_width=sw,
        stroke_fill=outline,
        align=align,
        spacing=1,
    )
    img.paste(tile, (x1, y1))


def patch_all_tgas() -> dict[str, bytes]:
    """Return dict of filename.tga -> patched CTPK bytes (to be applied to EVERY .pac containing that filename)."""
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    out_blobs = {}

    PINK = (255, 60, 175, 255)
    PURPLE = (135, 85, 195, 255)
    WHITE = (255, 255, 255, 255)
    BLACK = (0, 0, 0, 255)
    DARK = (40, 40, 45, 255)
    LAVENDER = (180, 185, 225, 255)
    ORANGE = (255, 175, 20, 255)
    GREEN = (60, 230, 90, 255)
    LIME = (140, 255, 120, 255)
    YELLOW = (255, 230, 40, 255)
    MAGENTA = (240, 60, 190, 255)
    CYAN = (60, 210, 255, 255)
    BLUE = (40, 130, 255, 255)
    RED = (255, 70, 60, 255)
    NONE = (0, 0, 0, 0)

    # Format: (source_pac, filename, list of (box, text, fill, outline, stroke_w, align, bg_fill[, clear_box]))
    # Every box below matches the EXACT pixel rectangle extracted from the game's .spr UV tables!
    specs = [
        # === MESSAGE WINDOW (meswin00.spr) ===
        ("menu_com", "meswin00.tga", [
            ((128, 112, 160, 132), "Yes", WHITE, BLACK, 2, "center", NONE),
            ((164, 112, 208, 132), "No", WHITE, BLACK, 2, "center", NONE),
            ((128, 132, 160, 152), "Yes", LAVENDER, BLACK, 2, "center", NONE),
            ((164, 132, 208, 152), "No", LAVENDER, BLACK, 2, "center", NONE),
            ((128, 152, 176, 172), "Join", WHITE, BLACK, 2, "center", NONE),
            ((176, 152, 240, 172), "Cancel", WHITE, BLACK, 2, "center", NONE),
            ((128, 172, 176, 192), "Join", LAVENDER, BLACK, 2, "center", NONE),
            ((176, 172, 240, 192), "Cancel", LAVENDER, BLACK, 2, "center", NONE),
            ((84, 232, 116, 244), "Next", WHITE, BLACK, 1, "center", NONE),
        ]),
        # === ROOM MENU 01 (roommenu00.spr) ===
        ("menu_com", "roommenu01.tga", [
            ((4, 68, 60, 88), "Start", WHITE, BLACK, 2, "center", NONE),
            ((64, 68, 108, 88), "Cancel", WHITE, BLACK, 2, "center", NONE),
        ]),
        # === OPTIONS / SETTINGS (option0.spr) ===
        ("menu_com", "option0.tga", [
            ((180, 4, 208, 16), "Back", WHITE, BLACK, 1, "center", NONE),
            ((180, 16, 204, 28), "Game", WHITE, BLACK, 1, "center", NONE),
            ((204, 52, 255, 68), "Smooth", WHITE, BLACK, 2, "center", NONE),
            ((132, 120, 196, 136), "SFX", WHITE, BLACK, 1, "left", NONE),
            ((196, 120, 236, 136), "Voice", WHITE, BLACK, 1, "left", NONE),
            ((132, 136, 184, 152), "BGM", WHITE, BLACK, 1, "left", NONE),
            ((184, 136, 248, 152), "Camera", WHITE, BLACK, 1, "left", NONE),
            ((132, 152, 168, 168), "Auto", WHITE, BLACK, 1, "left", NONE),
            ((172, 152, 212, 168), "Save", WHITE, BLACK, 1, "left", NONE),
            ((216, 152, 244, 163), "OK", WHITE, BLACK, 1, "center", NONE, (216, 152, 255, 164)),
            ((132, 168, 232, 184), "Return to Title", WHITE, BLACK, 1, "left", NONE),
            ((132, 184, 176, 200), "Smooth", WHITE, BLACK, 1, "center", NONE),
            ((176, 184, 240, 200), "Snap", WHITE, BLACK, 1, "center", NONE),
            ((136, 200, 168, 216), "Fast", WHITE, BLACK, 1, "center", NONE),
            ((168, 200, 200, 216), "Slow", WHITE, BLACK, 1, "center", NONE),
            ((200, 200, 228, 216), "On", WHITE, BLACK, 1, "center", NONE),
            ((228, 200, 255, 216), "Off", WHITE, BLACK, 1, "center", NONE),
            ((4, 204, 132, 224), "Settings", WHITE, BLACK, 2, "center", NONE),
            ((148, 220, 181, 231), "Reset", WHITE, BLACK, 1, "center", NONE, (136, 220, 184, 231)),
            ((188, 220, 216, 231), "Play", WHITE, BLACK, 1, "center", NONE),
            ((220, 220, 248, 232), "Edit", WHITE, BLACK, 1, "center", NONE),
            ((136, 232, 164, 244), "OK", WHITE, BLACK, 1, "center", NONE),
            ((168, 232, 204, 244), "Done", WHITE, BLACK, 1, "center", NONE),
            ((204, 232, 232, 244), "Select", WHITE, BLACK, 1, "center", NONE),
        ]),
        # === TITLE MENU (titlemenu0.spr) ===
        ("menu_com", "titlemenu0.tga", [
            ((40, 8, 168, 40), "to Start!", WHITE, PINK, 2, "center", NONE),
            ((8, 156, 136, 184), "Continue", WHITE, PINK, 2, "center", NONE),
            ((144, 152, 260, 184), "Psychic Lab", WHITE, PINK, 2, "center", NONE),
            ((12, 200, 132, 224), "Continue", WHITE, PURPLE, 2, "center", NONE),
            ((148, 196, 260, 224), "Psychic Lab", WHITE, PURPLE, 2, "center", NONE),
            ((8, 236, 120, 264), "Solo Train", WHITE, PINK, 2, "center", NONE),
            ((128, 232, 240, 264), "Multiplayer", WHITE, PINK, 2, "center", NONE),
            ((8, 276, 120, 304), "Solo Train", WHITE, PURPLE, 2, "center", NONE),
            ((128, 276, 240, 304), "Multiplayer", WHITE, PURPLE, 2, "center", NONE),
            ((372, 160, 412, 172), "OK", WHITE, BLACK, 1, "center", NONE),
            ((420, 160, 452, 172), "Back", WHITE, BLACK, 1, "center", NONE),
            ((276, 184, 324, 196), "New Game", WHITE, BLACK, 1, "left", NONE),
            ((8, 324, 184, 344), "Continue from last save", WHITE, BLACK, 2, "left", NONE),
            ((192, 324, 376, 344), "Psychic power training", WHITE, BLACK, 2, "left", NONE),
            ((8, 348, 124, 368), "Train solo", WHITE, BLACK, 2, "left", NONE),
            ((8, 372, 272, 392), "Train with up to 4 via Download Play", WHITE, BLACK, 2, "left", NONE),
        ]),
        # === ROOM MENU 00 (roommenu00.spr) ===
        ("menu_com", "roommenu00.tga", [
            ((116, 4, 200, 36), "Options", WHITE, PINK, 2, "center", NONE),
            ((204, 4, 324, 36), "Sound Test", WHITE, PINK, 2, "center", NONE),
            ((324, 4, 428, 36), "Info", WHITE, PINK, 2, "center", NONE),
            ((116, 40, 252, 72), "Story Mode", WHITE, PINK, 2, "center", NONE),
            ((256, 40, 408, 72), "Power-Up Plan", WHITE, PINK, 2, "center", NONE),
            ((4, 80, 144, 112), "Psychic Lab", WHITE, PINK, 2, "center", NONE),
            ((356, 452, 508, 484), "Fashion", WHITE, PINK, 2, "center", NONE),
            ((4, 340, 300, 360), "Story Mode: Save Earth from disaster", WHITE, BLACK, 2, "left", NONE),
            ((300, 340, 444, 360), "Change Kusuo's look", WHITE, BLACK, 2, "left", NONE),
            ((4, 364, 224, 384), "Upgrade control device", WHITE, BLACK, 2, "left", NONE),
            ((228, 364, 444, 384), "Change room BGM", WHITE, BLACK, 2, "left", NONE),
            ((4, 388, 252, 408), "Psychic training mode", WHITE, BLACK, 2, "left", NONE),
            ((256, 388, 384, 408), "Game settings", WHITE, BLACK, 2, "left", NONE),
            ((4, 412, 176, 432), "View collected info", WHITE, BLACK, 2, "left", NONE),
            ((64, 436, 236, 456), "Raise Kusuo's powers", WHITE, BLACK, 2, "left", NONE),
            ((448, 340, 508, 352), "Reset", WHITE, BLACK, 1, "left", NONE),
            ((448, 352, 476, 364), "Sel.", WHITE, BLACK, 1, "center", NONE, (448, 352, 508, 364)),
            ((448, 364, 476, 376), "Edit", WHITE, BLACK, 1, "center", NONE, (448, 364, 508, 376)),
            ((448, 376, 476, 388), "OK", WHITE, BLACK, 1, "center", NONE, (448, 376, 508, 388)),
            ((96, 458, 184, 470), "Done", WHITE, BLACK, 1, "left", NONE),
            ((188, 460, 232, 472), "QR Code", WHITE, BLACK, 1, "center", NONE),
            ((236, 458, 274, 470), "Reset", WHITE, BLACK, 1, "center", NONE),
            ((276, 460, 316, 472), "Play", WHITE, BLACK, 1, "center", NONE),
            ((100, 472, 140, 484), "OK", WHITE, BLACK, 1, "center", NONE, (96, 468, 140, 484)),
            ((148, 472, 180, 484), "Back", WHITE, BLACK, 1, "center", NONE, (148, 468, 180, 484)),
            ((184, 472, 224, 484), "Select", WHITE, BLACK, 1, "center", NONE, (184, 468, 224, 484)),
            ((228, 472, 308, 484), "Power Up", WHITE, BLACK, 1, "center", NONE),
            ((312, 472, 352, 484), "Change", WHITE, BLACK, 1, "center", NONE, (312, 468, 356, 484)),
        ]),
        # === ROOM MENU 02: POWER-UP & STATUS (roommenu00.spr) ===
        ("menu_com", "roommenu02.tga", [
            ((4, 4, 80, 20), "Psychokinesis", WHITE, BLACK, 1, "left", NONE, None, 13),
            ((80, 4, 144, 20), "Telepathy", WHITE, BLACK, 1, "left", NONE, None, 13),
            ((148, 4, 184, 20), "X-Ray", WHITE, BLACK, 1, "left", NONE, None, 13),
            ((188, 4, 252, 20), "Invisibility", WHITE, BLACK, 1, "left", NONE, None, 13),
            ((4, 24, 68, 40), "Clairvoyance", WHITE, BLACK, 1, "left", NONE, None, 13),
            ((72, 24, 108, 40), "Power", WHITE, BLACK, 1, "left", NONE, None, 13),
            ((112, 24, 164, 40), "Stress", WHITE, BLACK, 1, "left", NONE, None, 13),
            ((168, 24, 216, 40), "Apport", WHITE, BLACK, 1, "left", NONE, None, 13),
            ((4, 80, 60, 92), "Owned", WHITE, BLACK, 1, "left", NONE),
            ((64, 80, 96, 92), "Held", WHITE, BLACK, 1, "center", NONE, (64, 80, 100, 92)),
            ((4, 96, 132, 116), "Faster activation", WHITE, BLACK, 2, "left", NONE),
            ((4, 116, 196, 136), "Easier to see when rubbing", WHITE, BLACK, 2, "left", NONE),
            ((4, 136, 228, 156), "Lower Ψ Power cost", WHITE, BLACK, 2, "left", NONE),
            ((4, 156, 200, 176), "Higher Max Ψ Power", WHITE, BLACK, 2, "left", NONE),
            ((4, 176, 144, 196), "Stress resistance", WHITE, BLACK, 2, "left", NONE),
            ((4, 196, 184, 216), "Easier item pickup", WHITE, BLACK, 2, "left", NONE),
        ]),
        # === ROOM MENU 04: INFO / FASHION / QR (roommenu00.spr) ===
        ("menu_com", "roommenu04.tga", [
            ((4, 4, 64, 16), "Psychokinesis", WHITE, BLACK, 1, "left", NONE, None, 10),
            ((4, 16, 56, 28), "Telepathy", WHITE, BLACK, 1, "left", NONE, None, 10),
            ((4, 28, 36, 40), "X-Ray", WHITE, BLACK, 1, "left", NONE, None, 10),
            ((4, 40, 52, 52), "Invisibility", WHITE, BLACK, 1, "left", NONE, None, 10),
            ((4, 52, 52, 64), "Clairvoyance", WHITE, BLACK, 1, "left", NONE, None, 10),
            ((4, 64, 36, 76), "Power", WHITE, BLACK, 1, "left", NONE, None, 10),
            ((4, 76, 44, 88), "Stress", WHITE, BLACK, 1, "left", NONE, None, 10),
            ((4, 88, 44, 100), "Apport", WHITE, BLACK, 1, "left", NONE, None, 10),
            ((4, 104, 72, 116), "Control Device", PINK, BLACK, 1, "left", NONE),
            ((4, 116, 44, 128), "Outfits", PINK, BLACK, 1, "left", NONE),
            ((96, 100, 228, 120), "Scan QR Code", WHITE, BLACK, 2, "center", NONE),
            ((4, 132, 80, 148), "Missions Clear", WHITE, BLACK, 1, "left", NONE, None, 12),
            ((82, 132, 154, 148), "Complete %", WHITE, BLACK, 1, "left", NONE, None, 12),
            ((156, 132, 228, 148), "Play Time", WHITE, BLACK, 1, "left", NONE, None, 12),
            ((4, 148, 52, 164), "Outfits", WHITE, BLACK, 1, "left", NONE, None, 12),
            ((56, 148, 128, 164), "Devices", WHITE, BLACK, 1, "left", NONE, None, 12),
            ((132, 148, 208, 164), "Text T-Shirts", WHITE, BLACK, 1, "left", NONE, None, 12),
            ((4, 164, 82, 180), "Situations", WHITE, BLACK, 1, "left", NONE, None, 12),
            ((84, 164, 160, 180), "Secret Scenes", WHITE, BLACK, 1, "left", NONE, None, 12),
            ((4, 184, 140, 204), "Download Play:", WHITE, BLACK, 2, "left", NONE),
            ((4, 204, 128, 224), "Train up to 4 players", WHITE, BLACK, 2, "left", NONE),
            ((4, 228, 200, 244), "Align QR Code inside camera frame", WHITE, ORANGE, 1, "left", NONE),
        ]),
        # === BOOT UI TEXTURES ===
        ("boot", "talk_window.tga", [
            ((128, 212, 160, 224), "Back", WHITE, BLACK, 1, "center", NONE),
            ((162, 212, 202, 224), "OK", WHITE, BLACK, 1, "center", NONE),
            ((204, 212, 236, 224), "Next", WHITE, BLACK, 1, "center", NONE),
            ((238, 212, 270, 224), "Quit", WHITE, BLACK, 1, "center", NONE),
            ((272, 212, 324, 224), "Cancel", WHITE, BLACK, 1, "center", NONE),
            ((328, 212, 360, 224), "Next", WHITE, BLACK, 1, "center", NONE),
            ((364, 212, 444, 224), "Quit Mission", WHITE, BLACK, 1, "center", NONE),
        ]),
        ("boot", "talk_button00.tga", [
            ((64, 32, 128, 64), "Next", WHITE, BLACK, 2, "center", NONE),
            ((0, 64, 64, 96), "Back", WHITE, BLACK, 2, "center", NONE),
        ]),
        ("boot", "tutorial00.tga", [
            ((34, 4, 172, 34), "Controls", WHITE, GREEN, 2, "center", (70, 70, 70, 255)),
            ((18, 64, 96, 86), "Look Around", DARK, WHITE, 0, "center", WHITE),
            ((18, 128, 96, 150), "Walk", DARK, WHITE, 0, "center", WHITE),
            ((18, 180, 96, 198), "Touch Radar", WHITE, PINK, 0, "center", (255, 88, 165, 255)),
            ((18, 202, 96, 222), "Clairvoyance", DARK, WHITE, 0, "center", WHITE),
            ((324, 34, 382, 56), "X-Ray", DARK, WHITE, 0, "center", WHITE),
            ((324, 90, 382, 112), "Telepathy", DARK, WHITE, 0, "center", WHITE),
            ((324, 146, 382, 168), "Psychokinesis", DARK, WHITE, 0, "center", WHITE),
            ((300, 200, 382, 224), "Invisibility\nRun (2x Tap)", DARK, WHITE, 0, "center", WHITE),
        ]),
        ("boot", "gage00.tga", [
            ((272, 256, 328, 277), "STRESS", YELLOW, PINK, 2, "center", NONE, (272, 256, 328, 280)),
            ((102, 303, 194, 317), "SUCCESS", WHITE, BLACK, 0, "center", (255, 16, 140, 255)),
            ((312, 299, 400, 313), "FAILED", WHITE, BLACK, 0, "center", (0, 142, 255, 255)),
        ]),
        ("boot", "game_under00.tga", [
            ((4, 84, 40, 96), "Equip", PINK, BLACK, 1, "left", NONE),
            ((4, 104, 60, 116), "Psychokinesis", LAVENDER, BLACK, 1, "left", NONE),
            ((4, 116, 56, 128), "Telepathy", LAVENDER, BLACK, 1, "left", NONE),
            ((4, 128, 36, 140), "X-Ray", LAVENDER, BLACK, 1, "left", NONE),
            ((4, 140, 56, 152), "Invisibility", LAVENDER, BLACK, 1, "left", NONE),
            ((4, 152, 52, 164), "Clairvoyance", PINK, BLACK, 1, "left", NONE),
            ((4, 164, 36, 176), "Power", PINK, BLACK, 1, "left", NONE),
            ((4, 176, 44, 188), "Stress", PINK, BLACK, 1, "left", NONE),
            ((4, 188, 44, 200), "Apport", PINK, BLACK, 1, "left", NONE),
            ((60, 152, 212, 164), "Touch Radar: Clairvoyance", WHITE, BLACK, 1, "left", NONE),
            ((128, 168, 172, 180), "Menu", WHITE, BLACK, 1, "center", NONE),
            ((168, 192, 204, 204), "Next", WHITE, BLACK, 1, "center", NONE),
            ((168, 204, 216, 216), "Skip", WHITE, BLACK, 1, "center", NONE),
            ((92, 220, 164, 232), "Resume", WHITE, BLACK, 1, "center", NONE),
            ((168, 220, 208, 232), "Retire", WHITE, BLACK, 1, "center", NONE),
        ]),
        ("boot", "game_under01.tga", [
            ((4, 4, 252, 24), "Find the destination", WHITE, BLACK, 2, "left", NONE),
            ((4, 24, 252, 44), "Use Telepathy to investigate", WHITE, BLACK, 2, "left", NONE),
            ((4, 44, 252, 64), "Search with X-Ray", WHITE, BLACK, 2, "left", NONE),
            ((4, 64, 252, 84), "Use Psychokinesis", WHITE, BLACK, 2, "left", NONE),
            ((4, 84, 252, 104), "Search with Clairvoyance & X-Ray", WHITE, BLACK, 2, "left", NONE),
            ((4, 104, 252, 124), "Defeat K-Mechas with Psychokinesis", WHITE, BLACK, 2, "left", NONE),
            ((4, 124, 252, 144), "Defeat the Kugutsu", WHITE, BLACK, 2, "left", NONE),
            ((4, 144, 252, 164), "Defeat K-Mechas & Kugutsu", WHITE, BLACK, 2, "left", NONE),
            ((4, 164, 252, 184), "Defeat Boss Kugutsu X", WHITE, BLACK, 2, "left", NONE),
        ]),
        ("boot", "gameover.tga", [
            ((108, 32, 392, 96), "GAME OVER", MAGENTA, WHITE, 3, "center", NONE, (100, 24, 404, 104)),
        ]),
        ("boot", "gamestart00.tga", [
            ((8, 0, 256, 64), "TIME UP", WHITE, PINK, 3, "center", NONE),
            ((8, 64, 336, 128), "MISSION CLEAR", WHITE, GREEN, 3, "center", NONE),
            ((344, 64, 424, 104), "RANK", WHITE, BLACK, 2, "center", NONE),
        ]),
        ("boot", "result0.tga", [
            ((4, 4, 132, 24), "Mission Results", WHITE, BLACK, 2, "left", NONE),
            ((4, 28, 84, 44), "Clear Time", PINK, BLACK, 1, "left", NONE),
            ((4, 48, 96, 64), "Stress Taken", PINK, BLACK, 1, "left", NONE),
            ((4, 68, 96, 84), "Chips Found", PINK, BLACK, 1, "left", NONE),
            ((4, 88, 88, 104), "MAX Ψ Combo", PINK, BLACK, 1, "left", NONE),
            ((4, 108, 72, 124), "X-Ray Uses", PINK, BLACK, 1, "left", NONE),
            ((4, 128, 96, 144), "Telepathy Uses", PINK, BLACK, 1, "left", NONE),
        ]),
        ("boot", "result3.tga", [
            ((128, 168, 172, 180), "Menu", WHITE, BLACK, 1, "center", NONE),
            ((92, 220, 164, 232), "Resume", WHITE, BLACK, 1, "center", NONE),
            ((168, 220, 208, 232), "Retire", WHITE, BLACK, 1, "center", NONE),
        ]),
        ("boot", "underscreen.tga", [
            ((8, 218, 220, 238), "Find the next point!", WHITE, BLACK, 1, "left", BLACK),
        ]),
        ("system_cia", "sys_window.tga", [
            ((0, 96, 32, 112), "Yes", BLACK, WHITE, 0, "center", NONE),
            ((36, 96, 76, 112), "No", BLACK, WHITE, 0, "center", NONE),
            ((84, 88, 158, 108), "New Game", WHITE, BLACK, 2, "center", NONE),
            ((84, 108, 158, 126), "Continue", WHITE, BLACK, 2, "center", NONE),
            ((164, 108, 222, 126), "Debug", WHITE, BLACK, 2, "center", NONE),
        ]),
        # === PSYCHIC LAB MAIN MENU & RESULTS & DOWNLOAD PLAY (y_test / esp_*) ===
        ("y_test", "kaihatu00.tga", [
            ((44, 20, 172, 48), "Multiplayer Lab", WHITE, GREEN, 2, "center", NONE),
            ((44, 52, 128, 72), "Tallying...", WHITE, BLACK, 2, "left", NONE, (44, 52, 164, 72)),
            ((16, 180, 76, 196), "Old", DARK, WHITE, 0, "center", (170, 170, 175, 255)),
            ((116, 180, 156, 196), "X-Ray", GREEN, BLACK, 1, "center", BLACK),
            ((160, 180, 196, 196), "Vision", RED, BLACK, 1, "center", BLACK),
            ((232, 180, 296, 196), "New", DARK, WHITE, 0, "center", (170, 170, 175, 255)),
            ((4, 200, 84, 220), "Excellent", WHITE, BLACK, 2, "center", NONE),
            ((88, 200, 168, 220), "Very Good", WHITE, BLACK, 2, "center", NONE),
            ((172, 200, 208, 220), "Good", WHITE, BLACK, 2, "center", NONE),
            ((212, 200, 276, 220), "So-So", WHITE, BLACK, 2, "center", NONE),
            ((280, 200, 344, 220), "Try Harder", WHITE, BLACK, 2, "center", NONE),
            ((8, 224, 80, 272), "Breath", WHITE, ORANGE, 3, "center", NONE),
            ((88, 224, 160, 272), "Tele-\nkinesis", WHITE, ORANGE, 3, "center", NONE),
            ((168, 224, 244, 272), "X-Ray", WHITE, ORANGE, 3, "center", NONE),
            ((256, 224, 328, 272), "Pre-\ncog", WHITE, ORANGE, 3, "center", NONE),
            ((344, 224, 468, 256), "Best Record", WHITE, BLUE, 2, "center", NONE),
            ((344, 256, 448, 288), "Last Record", WHITE, BLUE, 2, "center", NONE),
            ((456, 272, 496, 284), "Guide", WHITE, BLACK, 1, "center", NONE),
            ((8, 280, 240, 304), "Breathing technique to awaken powers", WHITE, PINK, 2, "left", NONE),
            ((8, 304, 280, 328), "Move objects with your mind alone", WHITE, PINK, 2, "left", NONE),
            ((8, 328, 200, 352), "See straight through objects", WHITE, PINK, 2, "left", NONE),
            ((8, 352, 172, 376), "Predict the future", WHITE, PINK, 2, "left", NONE),
            ((176, 352, 288, 372), "Best Record", WHITE, PINK, 2, "center", NONE),
            ((292, 360, 360, 380), "Status", WHITE, PINK, 2, "center", NONE),
            ((472, 292, 488, 308), "pt", WHITE, BLACK, 1, "center", NONE),
            ((472, 312, 488, 328), "pt", WHITE, BLACK, 1, "center", NONE),
            ((410, 344, 456, 356), "OK", WHITE, BLACK, 1, "center", NONE),
            ((460, 344, 492, 356), "Back", WHITE, BLACK, 1, "center", NONE),
            ((376, 364, 404, 376), "Start", WHITE, BLACK, 1, "center", NONE),
            ((408, 364, 488, 376), "To Title", WHITE, BLACK, 1, "center", NONE),
            ((372, 380, 404, 392), "Quit", WHITE, BLACK, 1, "center", NONE),
            ((408, 380, 448, 392), "Test", WHITE, BLACK, 1, "center", NONE),
            ((448, 380, 488, 392), "Report", WHITE, BLACK, 1, "center", NONE),
            ((8, 384, 240, 400), "Touch a psychic power to train!", WHITE, BLACK, 1, "left", NONE),
            ((448, 400, 496, 456), "Pts", WHITE, PINK, 3, "center", NONE),
        ]),
        ("y_test", "kaihatu02.tga", [
            ((4, 92, 188, 124), "Ultimate Psychic!", WHITE, PINK, 3, "center", NONE),
            ((192, 92, 328, 124), "Amazing Power!", WHITE, PINK, 3, "center", NONE),
            ((332, 92, 488, 124), "Great Potential!", WHITE, PINK, 3, "center", NONE),
            ((4, 128, 124, 160), "Keep Trying!", WHITE, PINK, 3, "center", NONE),
            ((128, 128, 252, 164), "Awesome!!", WHITE, PURPLE, 3, "center", NONE),
            ((256, 128, 420, 164), "Focus Harder!", WHITE, PURPLE, 3, "center", NONE),
            ((244, 164, 412, 200), "Not Bad!", WHITE, PURPLE, 3, "center", NONE),
            ((4, 200, 44, 224), "Test", WHITE, BLACK, 2, "center", NONE),
            ((100, 200, 244, 236), "Don't Give Up!", WHITE, PURPLE, 3, "center", NONE),
            ((244, 200, 388, 236), "Pretty Good!", WHITE, PURPLE, 3, "center", NONE),
            ((436, 192, 508, 220), "MISS!", WHITE, ORANGE, 3, "center", NONE),
            ((416, 224, 508, 252), "CORRECT!", WHITE, BLUE, 3, "center", NONE),
        ]),
        ("y_test", "downloadplay0.tga", [
            ((4, 4, 124, 36), "Recruiting", WHITE, BLACK, 2, "center", NONE),
            ((124, 4, 152, 36), "...", WHITE, BLACK, 2, "center", NONE),
            ((260, 4, 348, 36), "Done", WHITE, BLACK, 2, "center", NONE),
            ((352, 4, 440, 36), "Waiting", WHITE, BLACK, 2, "center", NONE),
            ((156, 16, 220, 32), "Joined", DARK, WHITE, 0, "center", WHITE),
            ((4, 36, 124, 68), "Sending", WHITE, BLACK, 2, "center", NONE),
            ((124, 36, 152, 68), "...", WHITE, BLACK, 2, "center", NONE),
            ((260, 40, 412, 60), "Search complete", WHITE, BLACK, 2, "left", NONE),
            ((260, 60, 412, 80), "Broadcast complete", WHITE, BLACK, 2, "left", NONE),
            ((4, 72, 176, 92), "Select players to join", WHITE, BLACK, 2, "left", NONE, (4, 72, 180, 92)),
            ((260, 80, 404, 100), "Waiting...", WHITE, BLACK, 2, "left", NONE),
            ((4, 92, 184, 112), "Broadcasting...", WHITE, BLACK, 2, "left", NONE),
            ((84, 140, 116, 152), "Back", WHITE, BLACK, 1, "center", NONE),
            ((116, 140, 156, 152), "OK", WHITE, BLACK, 1, "center", NONE),
            ((160, 140, 220, 152), "Rescan", WHITE, BLACK, 1, "center", NONE),
            ((84, 156, 124, 168), "Send", WHITE, BLACK, 1, "center", NONE),
            ((128, 156, 168, 168), "Start", WHITE, BLACK, 1, "center", NONE),
            ((172, 156, 200, 168), "Game", WHITE, BLACK, 1, "center", NONE),
            ((4, 172, 120, 204), "Searching", WHITE, BLACK, 2, "center", NONE),
            ((120, 172, 152, 204), "...", WHITE, BLACK, 2, "center", NONE),
            ((156, 172, 200, 184), "Select", WHITE, BLACK, 1, "center", NONE),
            ((156, 188, 208, 200), "Cancel", WHITE, BLACK, 1, "center", NONE),
            ((4, 208, 168, 228), "Searching...", WHITE, BLACK, 2, "left", NONE),
        ]),
        # === PSYCHIC LAB MINIGAMES ===
        ("esp_kokyuu", "kaihatu40.tga", [
            ((8, 256, 248, 280), "Match your breathing & relax!", WHITE, BLACK, 2, "left", NONE),
        ]),
        ("esp_yochi", "kaihatu20.tga", [
            ((4, 428, 252, 452), "Predict where something will happen!", WHITE, BLACK, 2, "left", NONE),
        ]),
        # === X-RAY LAB MINIGAME PROMPTS (all 19 cards, exact .spr UV boxes!) ===
        ("esp_toushi", "kaihatu10.tga", [((4, 432, 240, 452), "Find Koriki-2 with X-Ray!", WHITE, BLACK, 2, "left", NONE, (4, 428, 240, 456))]),
        ("esp_toushi", "kaihatu11.tga", [((4, 428, 240, 452), "Find the striped pattern!", WHITE, BLACK, 2, "left", NONE)]),
        ("esp_toushi", "kaihatu12.tga", [((4, 428, 212, 452), "Find the wimpy card!", WHITE, BLACK, 2, "left", NONE)]),
        ("esp_toushi", "kaihatu13.tga", [((4, 428, 232, 452), "Pick the cash stack to win it!", WHITE, BLACK, 2, "left", NONE)]),
        ("esp_toushi", "kaihatu14.tga", [((4, 432, 220, 452), "Rustle... What's that presence?!", WHITE, BLACK, 2, "left", NONE)]),
        ("esp_toushi", "kaihatu15.tga", [((4, 432, 224, 452), "Find the guy you're crushing on!", WHITE, BLACK, 2, "left", NONE)]),
        ("esp_toushi", "kaihatu16.tga", [((4, 432, 276, 452), "Find the tough rival to defeat!", WHITE, BLACK, 2, "left", NONE)]),
        ("esp_toushi", "kaihatu17.tga", [((4, 432, 216, 452), "I'm not hiding anything, man!", WHITE, BLACK, 2, "left", NONE, (4, 432, 220, 452))]),
        ("esp_toushi", "kaihatu18.tga", [((4, 432, 276, 452), "My bento... Where's my bento?!", WHITE, BLACK, 2, "left", NONE)]),
        ("esp_toushi", "kaihatu19.tga", [((4, 432, 232, 452), "Who's glaring at me?!", WHITE, BLACK, 2, "left", NONE)]),
        ("esp_toushi", "kaihatu1B.tga", [((4, 432, 248, 452), "That thing you lick to be forgiven!", WHITE, BLACK, 2, "left", NONE)]),
        ("esp_toushi", "kaihatu1C.tga", [((4, 432, 260, 452), "Which one is the psychic son?", WHITE, BLACK, 2, "left", NONE)]),
        ("esp_toushi", "kaihatu1D.tga", [((4, 432, 256, 452), "Which grandkid melts my heart?", WHITE, BLACK, 2, "left", NONE, (4, 432, 264, 452))]),
        ("esp_toushi", "kaihatu1E.tga", [((4, 432, 264, 452), "What is he daydreaming about?", WHITE, BLACK, 2, "left", NONE)]),
        ("esp_toushi", "kaihatu1F.tga", [((4, 432, 196, 452), "Let's peek at the real face!", WHITE, BLACK, 2, "left", NONE)]),
        ("esp_toushi", "kaihatu1H.tga", [((4, 432, 128, 452), "O... Offu!!", WHITE, BLACK, 2, "left", NONE)]),
        ("esp_toushi", "kaihatu1I.tga", [((4, 432, 180, 452), "Mumble mumble...", WHITE, BLACK, 2, "left", NONE, (4, 432, 248, 452))]),
        ("esp_toushi", "kaihatu1a.tga", [((4, 432, 232, 452), "Who is my soulmate?", WHITE, BLACK, 2, "left", NONE)]),
        ("esp_toushi", "kaihatu1g.tga", [((4, 432, 236, 452), "Which brother beats the elder?", WHITE, BLACK, 2, "left", NONE)]),
        # === ALL 9 FULL-SCREEN IN-GAME TUTORIAL CARDS (tutorial01..08 + kaihatu_tutorial00) ===
        ("quest01", "tutorial01.tga", [
            ((40, 4, 244, 34), "Move & Camera", WHITE, GREEN, 2, "center", (74, 74, 74, 255)),
            ((24, 62, 282, 88), "Walk:   Circle Pad", DARK, WHITE, 0, "left", (244, 251, 226, 255)),
            ((24, 94, 282, 120), "Run:    Double-tap B Button", DARK, WHITE, 0, "left", (244, 251, 226, 255)),
            ((24, 126, 282, 152), "Look:   L Button / R Button", DARK, WHITE, 0, "left", (244, 251, 226, 255)),
        ]),
        ("quest01", "tutorial02.tga", [
            ((36, 4, 244, 34), "Psychokinesis", WHITE, GREEN, 2, "center", (74, 74, 74, 255)),
            ((18, 48, 190, 63), "Ψ (Psi) Gauge", LIME, DARK, 0, "left", (74, 74, 74, 255)),
            ((18, 65, 190, 102), "Drains when using powers.\nCan't use when empty.\nRecovers over time.", DARK, WHITE, 0, "left", WHITE),
            ((34, 189, 94, 204), "Top Screen", WHITE, BLACK, 0, "center", BLACK),
            ((228, 81, 374, 95), "Psychokinesis Mark", LIME, DARK, 0, "left", (74, 74, 74, 255)),
            ((210, 97, 374, 134), "When this mark appears,\nyou can use Psychokinesis!\nHold A until it activates!", DARK, WHITE, 0, "left", WHITE),
            ((210, 141, 374, 155), "Charge Time", LIME, DARK, 0, "left", (74, 74, 74, 255)),
            ((210, 157, 374, 178), "Time until Psychokinesis\nactivates.", DARK, WHITE, 0, "left", WHITE),
            ((210, 185, 374, 199), "K-Chip", LIME, DARK, 0, "left", (74, 74, 74, 255)),
            ((210, 201, 374, 230), "Dropped by defeated foes.\nUsed to upgrade your device.", DARK, WHITE, 0, "left", WHITE),
        ]),
        ("quest01", "tutorial03.tga", [
            ((36, 4, 244, 34), "Sight & Stress", WHITE, GREEN, 2, "center", (74, 74, 74, 255)),
            ((54, 47, 226, 62), "Stress Gauge", LIME, DARK, 0, "left", (74, 74, 74, 255)),
            ((54, 64, 226, 101), "Rises when people spot you.\nIf it fills up, your powers\ngo haywire -> GAME OVER!", DARK, WHITE, 0, "left", WHITE),
            ((34, 189, 94, 204), "Top Screen", WHITE, BLACK, 0, "center", BLACK),
            ((218, 153, 348, 167), "Line of Sight", LIME, DARK, 0, "left", (74, 74, 74, 255)),
            ((218, 169, 348, 206), "Unwanted stares that\nbuild up your Stress!\nStay out of their cone!", DARK, WHITE, 0, "left", WHITE),
        ]),
        ("quest02", "tutorial04.tga", [
            ((36, 4, 244, 34), "Clairvoyance", WHITE, GREEN, 2, "center", (74, 74, 74, 255)),
            ((210, 48, 382, 63), "Clairvoyance View", LIME, DARK, 0, "left", (74, 74, 74, 255)),
            ((210, 65, 382, 102), "Screen turns pink to reveal\nthings you'd normally miss!\nLook for hidden clues!", DARK, WHITE, 0, "left", WHITE),
            ((228, 121, 382, 135), "X-Ray Mark", LIME, DARK, 0, "left", (74, 74, 74, 255)),
            ((210, 137, 382, 166), "Find hidden items with X-Ray.\nPsychokinesis marks may\nappear here too.", DARK, WHITE, 0, "left", WHITE),
            ((210, 177, 382, 191), "Touch Radar", LIME, DARK, 0, "left", (74, 74, 74, 255)),
            ((210, 193, 382, 222), "Tap to activate Clairvoyance!\nCheck '?' icons for secrets!", DARK, WHITE, 0, "left", WHITE),
            ((18, 118, 78, 133), "Top Screen", WHITE, BLACK, 0, "center", BLACK),
            ((18, 214, 78, 229), "Bot. Screen", WHITE, BLACK, 0, "center", BLACK),
        ]),
        ("quest02", "tutorial05.tga", [
            ((36, 4, 244, 34), "X-Ray Vision", WHITE, GREEN, 2, "center", (74, 74, 74, 255)),
            ((228, 49, 382, 63), "X-Ray Mark", LIME, DARK, 0, "left", (74, 74, 74, 255)),
            ((210, 65, 382, 102), "When this mark appears,\nyou can use X-Ray Vision!\nPress X to activate!", DARK, WHITE, 0, "left", WHITE),
            ((210, 113, 382, 127), "Touch Slide", LIME, DARK, 0, "left", (74, 74, 74, 255)),
            ((210, 129, 382, 166), "Rub bushes or clothes on the\nTouch Screen to see through.\nWhat's hidden inside?", DARK, WHITE, 0, "left", WHITE),
            ((210, 177, 382, 191), "Hidden Objects", LIME, DARK, 0, "left", (74, 74, 74, 255)),
            ((210, 193, 382, 230), "Key items or secrets may be\nhiding inside! Press Cancel if\nyou don't want to see it!", DARK, WHITE, 0, "left", WHITE),
            ((18, 158, 78, 173), "Bot. Screen", WHITE, BLACK, 0, "center", BLACK),
        ]),
        ("quest03", "tutorial06.tga", [
            ((36, 4, 244, 34), "Telepathy", WHITE, GREEN, 2, "center", (74, 74, 74, 255)),
            ((228, 81, 382, 95), "Telepathy Mark", LIME, DARK, 0, "left", (74, 74, 74, 255)),
            ((210, 97, 382, 134), "When this mark appears,\nyou can use Telepathy!\nPress Y to activate!", DARK, WHITE, 0, "left", WHITE),
            ((210, 153, 382, 167), "Touch Slide", LIME, DARK, 0, "left", (74, 74, 74, 255)),
            ((210, 169, 382, 206), "Rub the hidden parts of their\nthoughts on the Touch Screen\nto uncover useful hints!", DARK, WHITE, 0, "left", WHITE),
            ((18, 158, 78, 173), "Bot. Screen", WHITE, BLACK, 0, "center", BLACK),
        ]),
        ("quest04", "tutorial07.tga", [
            ((36, 4, 244, 34), "Defeating Kugutsu", WHITE, GREEN, 2, "center", (74, 74, 74, 255)),
            ((12, 54, 164, 86), "First stop their movement\nwith Psychokinesis!", DARK, WHITE, 0, "center", (244, 251, 226, 255)),
            ((82, 118, 188, 144), "Choose either way\nto finish them!", PINK, WHITE, 0, "center", (244, 251, 226, 255)),
            ((224, 65, 382, 79), "Defeat via Telepathy", LIME, DARK, 0, "left", (74, 74, 74, 255)),
            ((210, 81, 382, 118), "Read their mind to destroy\nthe antenna on their head!", DARK, WHITE, 0, "left", WHITE),
            ((224, 137, 382, 151), "Defeat via X-Ray", LIME, DARK, 0, "left", (74, 74, 74, 255)),
            ((210, 153, 382, 190), "Find and destroy the K-Mecha\nhidden inside their body!", DARK, WHITE, 0, "left", WHITE),
            ((190, 206, 384, 228), "Watch out: there is a time limit!", PINK, WHITE, 0, "left", (244, 251, 226, 255)),
        ]),
        ("quest05", "tutorial08.tga", [
            ((36, 4, 244, 34), "Boss Kugutsu X", WHITE, GREEN, 2, "center", (74, 74, 74, 255)),
            ((124, 58, 376, 198), "It's the Kugutsu Boss!!\n\nYou must hit it with psychic\npowers multiple times to win!\n\nRead its movements first,\nthen strike with Psychokinesis!", DARK, WHITE, 0, "left", (244, 251, 226, 255)),
        ]),
        ("y_test", "kaihatu_tutorial00.tga", [
            ((42, 14, 284, 29), "Breathing Tips", PINK, DARK, 0, "left", (74, 74, 74, 255)),
            ((42, 31, 284, 68), "Breathing exercise to awaken powers.\nUp arrow: inhale quietly.\nDown arrow: blow into the mic.", DARK, WHITE, 0, "left", WHITE),
            ((118, 82, 358, 97), "X-Ray Tips", PINK, DARK, 0, "left", (74, 74, 74, 255)),
            ((118, 99, 358, 136), "Find the right card out of 5 using\nX-Ray! Faster answers score higher!", DARK, WHITE, 0, "left", WHITE),
            ((42, 150, 284, 165), "Precognition Tips", PINK, DARK, 0, "left", (74, 74, 74, 255)),
            ((42, 167, 284, 204), "Pick between 2 choices 3 times.\nSomething happens on the right one!\nMore hits mean a higher score!", DARK, WHITE, 0, "left", WHITE),
            ((36, 214, 290, 234), "Press START to quit a minigame.", PINK, WHITE, 0, "left", (228, 220, 245, 255)),
        ]),
    ]

    for pac_dir, fn, labels in specs:
        orig_path = os.path.join(UNPACKED_DIR, pac_dir, fn)
        with open(orig_path, "rb") as f:
            orig_bytes = f.read()
        img = decode_ctpk(orig_bytes).rotate(-90, expand=True)
        for item in labels:
            if len(item) == 9:
                box, text, fill, outline, sw, align, bg_fill, cbox, mfont = item
            elif len(item) == 8:
                box, text, fill, outline, sw, align, bg_fill, cbox = item
                mfont = None
            else:
                box, text, fill, outline, sw, align, bg_fill = item
                cbox = None
                mfont = None
            replace_label(img, box, text, fill=fill, outline=outline, stroke_w=sw, align=align, bg_fill=bg_fill, clear_box=cbox, max_font=mfont)
        # Save preview
        bg = Image.new("RGBA", img.size, (40, 40, 48, 255))
        bg.paste(img, (0, 0), img)
        bg.save(os.path.join(PREVIEW_DIR, f"{pac_dir}_{fn[:-4]}.png"))
        # Rotate back 90 deg CCW and encode into original CTPK format
        out_img = img.rotate(90, expand=True)
        out_blobs[fn] = encode_ctpk(orig_bytes, out_img)
        print(f"Patched {pac_dir}/{fn:18s} ({len(labels):2d} labels, {len(out_blobs[fn]):7d} bytes)")

    return out_blobs


if __name__ == "__main__":
    patch_all_tgas()
