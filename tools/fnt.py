#!/usr/bin/env python3
"""Edit 3DS FONT (.fnt) files safely: 4bpp 8x8 Morton-tiled textures + exact cell_h stride + palette protection."""

import struct
from PIL import Image, ImageDraw, ImageFont

FONT_TTF = "/usr/share/fonts/google-droid-sans-fonts/DroidSans.ttf"
FONT_TALK_TTF = "/usr/share/fonts/google-noto/NotoSans-Condensed.ttf"

EXTRA_CHARS = [
    "\u2026",  # …
    "\u2014",  # —
    "\u2013",  # –
    "\u2019",  # ’
    "\u2018",  # ‘
    "\u201d",  # ”
    "\u201c",  # “
    "\u03a8",  # Ψ
    "\u00e9",  # é
    "\u266a",  # ♪
    "\u2605",  # ★
    "\u300c",  # 「
    "\u300d",  # 」
]

ALL_EN_CHARS = [chr(c) for c in range(0x20, 0x7F)] + EXTRA_CHARS


class FntFile:
    def __init__(self, data: bytes):
        self.raw = bytearray(data)
        assert self.raw[:4] == b"FONT"
        self.width_off = struct.unpack_from("<I", self.raw, 0x04)[0]
        self.pal_off = struct.unpack_from("<I", self.raw, 0x08)[0]
        self.tex_off = struct.unpack_from("<I", self.raw, 0x0C)[0]
        self.num_glyphs = struct.unpack_from("<I", self.raw, 0x20)[0]
        self.per_row = struct.unpack_from("<I", self.raw, 0x24)[0]
        self.rows = struct.unpack_from("<I", self.raw, 0x28)[0]
        self.cw = struct.unpack_from("<I", self.raw, 0x30)[0]
        self.ch = struct.unpack_from("<I", self.raw, 0x34)[0]
        # TRUE cell stride in the atlas (0x38 = cell_w, 0x3C = cell_h: 22 in font_talk, 20 in font!)
        self.cell_w = struct.unpack_from("<I", self.raw, 0x38)[0]
        self.cell_h = struct.unpack_from("<I", self.raw, 0x3C)[0]
        self.tex_w, self.tex_h = struct.unpack_from("<II", self.raw, 0x40)

    def _morton_byte_nib(self, x: int, y: int) -> tuple[int, int]:
        tx, ty = x >> 3, y >> 3
        lx, ly = x & 7, y & 7
        tile_idx = ty * (self.tex_w >> 3) + tx
        morton = (
            (lx & 1)
            | ((ly & 1) << 1)
            | ((lx & 2) << 1)
            | ((ly & 2) << 2)
            | ((lx & 4) << 2)
            | ((ly & 4) << 3)
        )
        return self.tex_off + tile_idx * 32 + (morton >> 1), 4 * (morton & 1)

    def get_pixel(self, x: int, y: int) -> int:
        idx, shift = self._morton_byte_nib(x, y)
        return (self.raw[idx] >> shift) & 0xF

    def set_pixel(self, x: int, y: int, val4: int) -> None:
        idx, shift = self._morton_byte_nib(x, y)
        mask = 0xF << shift
        self.raw[idx] = (self.raw[idx] & ~mask) | ((val4 & 0xF) << shift)

    def get_width(self, glyph_idx: int) -> int:
        return struct.unpack_from("<H", self.raw, self.width_off + glyph_idx * 2)[0]

    def set_width(self, glyph_idx: int, w: int) -> None:
        off = self.width_off + glyph_idx * 2
        assert off + 2 <= self.pal_off, f"Width write at {off:#x} would overwrite palette at {self.pal_off:#x}!"
        struct.pack_into("<H", self.raw, off, w)

    def render_ascii_glyphs(
        self,
        start_idx: int,
        font_size: int,
        y_offset: int,
        ttf_path: str = FONT_TTF,
        space_w: int = 5,
        tight: bool = False,
    ) -> dict[str, int]:
        """Render ALL_EN_CHARS starting at start_idx strictly within existing glyph & width-table bounds."""
        end_idx = start_idx + len(ALL_EN_CHARS)
        assert end_idx <= self.num_glyphs, f"end_idx {end_idx} exceeds num_glyphs {self.num_glyphs}"
        assert self.width_off + end_idx * 2 <= self.pal_off, "Would overwrite palette!"

        orig_pal = bytes(self.raw[self.pal_off : self.tex_off])

        ttf = ImageFont.truetype(ttf_path, font_size)
        charmap = {" ": 0x01}
        self.set_width(0x01, space_w)

        for i, ch in enumerate(ALL_EN_CHARS):
            if ch == " ":
                continue
            g = start_idx + i
            charmap[ch] = g
            gx = (g % self.per_row) * self.cell_w
            gy = (g // self.per_row) * self.cell_h

            # Clear entire cell (cell_w x cell_h) first so no leftover kanji pixels remain
            for cy in range(self.cell_h):
                if gy + cy < self.tex_h:
                    for cx in range(self.cell_w):
                        self.set_pixel(gx + cx, gy + cy, 0)

            bbox = ttf.getbbox(ch)
            img = Image.new("L", (self.cw, self.ch), 0)
            draw = ImageDraw.Draw(img)
            if tight:
                x0 = max(0, -bbox[0]) if bbox else 0
                draw.text((x0, y_offset), ch, fill=255, font=ttf)
                adv = int(round(ttf.getlength(ch)))
                if bbox:
                    adv = max(adv, bbox[2] + x0 + 1)
                adv = max(2, min(self.cw, adv))
            else:
                draw.text((1, y_offset), ch, fill=255, font=ttf)
                adv = int(round(ttf.getlength(ch))) + 1
                if bbox:
                    adv = max(adv, bbox[2] + 2)
                adv = max(3, min(self.cw, adv))
            self.set_width(g, adv)

            for y in range(self.ch):
                for x in range(self.cw):
                    px = img.getpixel((x, y))
                    self.set_pixel(gx + x, gy + y, (px + 8) // 17)

        # Verify palette was NOT touched by a single byte!
        assert bytes(self.raw[self.pal_off : self.tex_off]) == orig_pal, "Palette modified!"
        charmap["\n"] = 0xF00A
        return charmap

    def to_bytes(self) -> bytes:
        return bytes(self.raw)


if __name__ == "__main__":
    for rel, sidx, fsz in [("boot/font_talk.fnt", 0x390, 14), ("boot/font.fnt", 0x100, 13)]:
        raw = open(f"/home/omar/.gemini/antigravity/scratch/saiki-k-tl/extracted/pac_unpacked/{rel}", "rb").read()
        fnt = FntFile(raw)
        cmap = fnt.render_ascii_glyphs(sidx, font_size=fsz, y_offset=2)
        assert len(fnt.to_bytes()) == len(raw)
        print(f"Verified {rel}: len={len(raw)}, start=0x{sidx:x}, end=0x{sidx+len(ALL_EN_CHARS):x}, palette untouched!")
