#!/usr/bin/env python3
"""Translate all Japanese menu/button labels on menu_com CTPK (.tga) sprite sheets."""

import os
from PIL import Image, ImageDraw, ImageFont
from ctpk import decode_ctpk, encode_ctpk

FONT_BOLD = "/usr/share/fonts/google-droid-sans-fonts/DroidSans-Bold.ttf"
SRC_DIR = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl/extracted/pac_unpacked/menu_com"
PREVIEW_DIR = "/home/omar/.gemini/antigravity/brain/8227f81a-6160-4922-b01f-c46877880bba/scratch/menu_tgas_patched"


def replace_label(
    img: Image.Image,
    box: tuple[int, int, int, int],
    text: str,
    fill=(255, 255, 255, 255),
    outline=(0, 0, 0, 255),
    stroke_w: int = 2,
    align: str = "left",
):
    x1, y1, x2, y2 = box
    bw, bh = x2 - x1, y2 - y1
    # Clear original Japanese label
    img.paste((0, 0, 0, 0), (x1, y1, x2, y2))

    # Find largest font size that fits inside (bw - 2, bh - 2)
    best_font = None
    for sz in range(min(bh, 36), 6, -1):
        f = ImageFont.truetype(FONT_BOLD, sz)
        bbox = f.getbbox(text, stroke_width=stroke_w)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        if tw <= bw - 2 and th <= bh - 2:
            best_font = f
            break
    if best_font is None:
        best_font = ImageFont.truetype(FONT_BOLD, 7)

    draw = ImageDraw.Draw(img)
    bbox = best_font.getbbox(text, stroke_width=stroke_w)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    if align == "center":
        tx = x1 + (bw - tw) // 2 - bbox[0]
    elif align == "right":
        tx = x2 - tw - 1 - bbox[0]
    else:
        tx = x1 + 1 - bbox[0]
    ty = y1 + (bh - th) // 2 - bbox[1]
    draw.text((tx, ty), text, font=best_font, fill=fill, stroke_width=stroke_w, stroke_fill=outline)


def patch_all_menu_tgas() -> dict[str, bytes]:
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    out_blobs = {}

    PINK = (255, 60, 175, 255)
    PURPLE = (135, 85, 195, 255)
    WHITE = (255, 255, 255, 255)
    BLACK = (0, 0, 0, 255)
    LAVENDER = (180, 185, 225, 255)
    ORANGE = (255, 175, 20, 255)

    specs = {
        "meswin00.tga": [
            ((128, 112, 158, 128), "Yes", WHITE, BLACK, 2, "center"),
            ((160, 112, 206, 128), "No", WHITE, BLACK, 2, "center"),
            ((128, 128, 158, 148), "Yes", LAVENDER, BLACK, 2, "center"),
            ((160, 128, 206, 148), "No", LAVENDER, BLACK, 2, "center"),
            ((128, 148, 172, 170), "Join", WHITE, BLACK, 2, "center"),
            ((174, 148, 238, 170), "Cancel", WHITE, BLACK, 2, "center"),
            ((128, 170, 172, 192), "Join", LAVENDER, BLACK, 2, "center"),
            ((174, 170, 238, 192), "Cancel", LAVENDER, BLACK, 2, "center"),
            ((82, 226, 134, 244), "Next", WHITE, BLACK, 1, "left"),
        ],
        "roommenu01.tga": [
            ((4, 65, 62, 85), "Start", WHITE, BLACK, 2, "center"),
            ((65, 65, 110, 85), "Cancel", WHITE, BLACK, 2, "center"),
        ],
        "option0.tga": [
            ((176, 0, 222, 28), "Back to\nGame", WHITE, BLACK, 1, "center"),
            ((205, 48, 255, 64), "Smooth", WHITE, BLACK, 2, "center"),
            ((128, 114, 192, 130), "SFX", WHITE, BLACK, 1, "left"),
            ((194, 114, 240, 130), "Voice", WHITE, BLACK, 1, "left"),
            ((128, 130, 186, 146), "BGM", WHITE, BLACK, 1, "left"),
            ((188, 130, 255, 146), "Camera", WHITE, BLACK, 1, "left"),
            ((128, 146, 208, 162), "Auto-Save", WHITE, BLACK, 1, "left"),
            ((210, 146, 255, 162), "OK", WHITE, BLACK, 1, "center"),
            ((128, 162, 232, 178), "Return to Title", WHITE, BLACK, 1, "left"),
            ((128, 178, 182, 194), "Smooth", WHITE, BLACK, 1, "left"),
            ((184, 178, 242, 194), "Snap", WHITE, BLACK, 1, "left"),
            ((128, 194, 162, 210), "Fast", WHITE, BLACK, 1, "left"),
            ((164, 194, 200, 210), "Slow", WHITE, BLACK, 1, "left"),
            ((202, 194, 226, 210), "On", WHITE, BLACK, 1, "left"),
            ((228, 194, 255, 210), "Off", WHITE, BLACK, 1, "left"),
            ((6, 200, 128, 220), "Settings", WHITE, BLACK, 2, "center"),
            ((130, 212, 178, 228), "Default", WHITE, BLACK, 1, "left"),
            ((180, 212, 214, 228), "Play", WHITE, BLACK, 1, "left"),
            ((216, 212, 255, 228), "Change", WHITE, BLACK, 1, "left"),
            ((130, 228, 194, 244), "Saved!", WHITE, BLACK, 1, "left"),
            ((196, 228, 246, 244), "Select", WHITE, BLACK, 1, "left"),
        ],
        "titlemenu0.tga": [
            ((38, 2, 170, 42), "Press A!", WHITE, PINK, 2, "center"),
            ((6, 152, 134, 186), "Continue", WHITE, PINK, 2, "center"),
            ((142, 152, 260, 186), "Psychic\nTraining", WHITE, PINK, 2, "center"),
            ((6, 190, 134, 224), "Continue", WHITE, PURPLE, 2, "center"),
            ((142, 190, 260, 224), "Psychic\nTraining", WHITE, PURPLE, 2, "center"),
            ((6, 228, 124, 264), "Solo\nTraining", WHITE, PINK, 2, "center"),
            ((126, 228, 244, 264), "Multiplayer", WHITE, PINK, 2, "center"),
            ((6, 266, 124, 304), "Solo\nTraining", WHITE, PURPLE, 2, "center"),
            ((126, 266, 244, 304), "Multiplayer", WHITE, PURPLE, 2, "center"),
            ((366, 156, 412, 174), "OK", WHITE, BLACK, 1, "left"),
            ((416, 156, 464, 174), "Back", WHITE, BLACK, 1, "left"),
            ((268, 176, 336, 194), "New Game", WHITE, BLACK, 1, "left"),
            ((8, 322, 192, 344), "Continue from last save", WHITE, BLACK, 2, "left"),
            ((196, 322, 396, 344), "Psychic power training", WHITE, BLACK, 2, "left"),
            ((8, 346, 160, 368), "Train solo", WHITE, BLACK, 2, "left"),
            ((8, 370, 280, 392), "Train with up to 4 via Download Play", WHITE, BLACK, 2, "left"),
        ],
        "roommenu00.tga": [
            ((118, 2, 204, 34), "Options", WHITE, PINK, 2, "center"),
            ((206, 2, 318, 34), "Sound Test", WHITE, PINK, 2, "center"),
            ((320, 2, 428, 34), "Info", WHITE, PINK, 2, "center"),
            ((118, 34, 250, 66), "Story Mode", WHITE, PINK, 2, "center"),
            ((252, 34, 392, 66), "Power-Up Plan", WHITE, PINK, 2, "center"),
            ((2, 74, 146, 108), "Psychic Lab", WHITE, PINK, 2, "center"),
            ((352, 448, 510, 480), "Fashion", WHITE, PINK, 2, "center"),
            ((2, 336, 224, 356), "Story Mode: Save Earth from disaster", WHITE, BLACK, 2, "left"),
            ((226, 336, 444, 356), "Change Kusuo's appearance", WHITE, BLACK, 2, "left"),
            ((2, 360, 226, 380), "Upgrade control device", WHITE, BLACK, 2, "left"),
            ((228, 360, 444, 380), "Change room BGM", WHITE, BLACK, 2, "left"),
            ((2, 384, 260, 404), "Psychic training mode", WHITE, BLACK, 2, "left"),
            ((262, 384, 410, 404), "Game settings", WHITE, BLACK, 2, "left"),
            ((2, 408, 180, 428), "View collected info", WHITE, BLACK, 2, "left"),
            ((64, 430, 220, 448), "Raise Kusuo's powers", WHITE, BLACK, 2, "left"),
            ((448, 336, 510, 352), "Reset", WHITE, BLACK, 1, "left"),
            ((448, 352, 510, 366), "Select", WHITE, BLACK, 1, "left"),
            ((448, 366, 510, 380), "Change", WHITE, BLACK, 1, "left"),
            ((448, 380, 510, 394), "OK", WHITE, BLACK, 1, "left"),
            ((96, 446, 168, 462), "Done", WHITE, BLACK, 1, "left"),
            ((170, 446, 232, 462), "QR Code", WHITE, BLACK, 1, "left"),
            ((234, 446, 282, 462), "Default", WHITE, BLACK, 1, "left"),
            ((284, 446, 330, 462), "Play", WHITE, BLACK, 1, "left"),
            ((96, 462, 140, 480), "OK", WHITE, BLACK, 1, "left"),
            ((142, 462, 184, 480), "Back", WHITE, BLACK, 1, "left"),
            ((186, 462, 232, 480), "Select", WHITE, BLACK, 1, "left"),
            ((234, 462, 314, 480), "Power Up", WHITE, BLACK, 1, "left"),
            ((316, 462, 356, 480), "Edit", WHITE, BLACK, 1, "left"),
        ],
        "roommenu02.tga": [
            ((2, 0, 74, 16), "Psychokinesis", WHITE, BLACK, 1, "left"),
            ((76, 0, 134, 16), "Telepathy", WHITE, BLACK, 1, "left"),
            ((136, 0, 188, 16), "Clairvoyance", WHITE, BLACK, 1, "left"),
            ((190, 0, 254, 16), "Invisibility", WHITE, BLACK, 1, "left"),
            ((2, 16, 62, 32), "X-Ray", WHITE, BLACK, 1, "left"),
            ((64, 16, 112, 32), "Power", WHITE, BLACK, 1, "left"),
            ((114, 16, 164, 32), "Stress", WHITE, BLACK, 1, "left"),
            ((166, 16, 220, 32), "Apport", WHITE, BLACK, 1, "left"),
            ((2, 76, 58, 92), "Owned", WHITE, BLACK, 1, "left"),
            ((62, 76, 102, 92), "Held", WHITE, BLACK, 1, "left"),
            ((2, 94, 150, 112), "Faster activation", WHITE, BLACK, 2, "left"),
            ((2, 112, 200, 128), "Easier to see when rubbed", WHITE, BLACK, 2, "left"),
            ((2, 128, 226, 144), "Lower Psi Power cost", WHITE, BLACK, 2, "left"),
            ((2, 144, 210, 160), "Higher Max Psi Power", WHITE, BLACK, 2, "left"),
            ((2, 160, 144, 176), "Stress resistance", WHITE, BLACK, 2, "left"),
            ((2, 176, 198, 194), "Easier item pickup", WHITE, BLACK, 2, "left"),
        ],
        "roommenu04.tga": [
            ((0, 0, 64, 12), "Psychokinesis", WHITE, BLACK, 1, "left"),
            ((0, 12, 64, 24), "Telepathy", WHITE, BLACK, 1, "left"),
            ((0, 24, 64, 36), "Clairvoyance", WHITE, BLACK, 1, "left"),
            ((0, 36, 64, 48), "Invisibility", WHITE, BLACK, 1, "left"),
            ((0, 48, 64, 60), "X-Ray", WHITE, BLACK, 1, "left"),
            ((0, 60, 64, 72), "Power", WHITE, BLACK, 1, "left"),
            ((0, 72, 64, 84), "Stress", WHITE, BLACK, 1, "left"),
            ((0, 84, 64, 96), "Apport", WHITE, BLACK, 1, "left"),
            ((0, 96, 68, 112), "Device", PINK, BLACK, 1, "left"),
            ((0, 112, 68, 128), "Outfits", PINK, BLACK, 1, "left"),
            ((94, 98, 228, 120), "Scan QR Code", WHITE, BLACK, 2, "center"),
            ((2, 128, 96, 144), "Missions Clear", WHITE, BLACK, 1, "left"),
            ((98, 128, 168, 144), "Complete %", WHITE, BLACK, 1, "left"),
            ((170, 128, 244, 144), "Play Time", WHITE, BLACK, 1, "left"),
            ((2, 144, 54, 160), "Outfits", WHITE, BLACK, 1, "left"),
            ((56, 144, 134, 160), "Device", WHITE, BLACK, 1, "left"),
            ((136, 144, 220, 160), "Text T-Shirt", WHITE, BLACK, 1, "left"),
            ((2, 160, 92, 174), "Situations", WHITE, BLACK, 1, "left"),
            ((94, 160, 174, 174), "Secret Scenes", WHITE, BLACK, 1, "left"),
            ((2, 174, 150, 190), "Download Play:", WHITE, BLACK, 2, "left"),
            ((2, 190, 150, 206), "Train up to 4 players", WHITE, BLACK, 2, "left"),
            ((2, 222, 220, 244), "Align QR Code inside camera frame", WHITE, ORANGE, 1, "left"),
        ],
    }

    for fn, labels in specs.items():
        orig_path = os.path.join(SRC_DIR, fn)
        with open(orig_path, "rb") as f:
            orig_bytes = f.read()
        img = decode_ctpk(orig_bytes).rotate(-90, expand=True)
        for box, text, fill, outline, sw, align in labels:
            replace_label(img, box, text, fill=fill, outline=outline, stroke_w=sw, align=align)
        # Save preview
        bg = Image.new("RGBA", img.size, (40, 40, 48, 255))
        bg.paste(img, (0, 0), img)
        bg.save(os.path.join(PREVIEW_DIR, fn.replace(".tga", ".png")))
        # Rotate back 90 deg CCW (+90 in PIL) and encode CTPK
        out_img = img.rotate(90, expand=True)
        out_blobs[fn] = encode_ctpk(orig_bytes, out_img)
        print(f"Patched {fn} ({len(labels)} labels)")

    return out_blobs


if __name__ == "__main__":
    patch_all_menu_tgas()
