#!/usr/bin/env python3
"""Decode and encode 3DS CTPK textures (fmt=0 RGBA8888, fmt=3 RGB565, fmt=4 RGBA4444, fmt=13 ETC1A4)."""

import os
import struct
from PIL import Image

ETC1_MODIFIERS = (
    (2, 8, -2, -8),
    (5, 17, -5, -17),
    (9, 29, -9, -29),
    (13, 42, -13, -42),
    (18, 60, -18, -60),
    (24, 80, -24, -80),
    (33, 106, -33, -106),
    (47, 183, -47, -183),
)


def morton_idx(lx: int, ly: int) -> int:
    return (
        (lx & 1)
        | ((ly & 1) << 1)
        | ((lx & 2) << 1)
        | ((ly & 2) << 2)
        | ((lx & 4) << 2)
        | ((ly & 4) << 3)
    )


def _clamp8(v: int) -> int:
    return 0 if v < 0 else (255 if v > 255 else v)


def _sign3(v: int) -> int:
    return v - 8 if v >= 4 else v


def _decode_etc1_block(color_u64: int, alpha_u64: int | None, px, bx: int, by: int) -> None:
    flip = (color_u64 >> 32) & 1
    diff = (color_u64 >> 33) & 1
    t2 = (color_u64 >> 34) & 7
    t1 = (color_u64 >> 37) & 7
    if diff:
        r1 = (color_u64 >> 59) & 0x1F
        g1 = (color_u64 >> 51) & 0x1F
        b1 = (color_u64 >> 43) & 0x1F
        r2 = r1 + _sign3((color_u64 >> 56) & 7)
        g2 = g1 + _sign3((color_u64 >> 48) & 7)
        b2 = b1 + _sign3((color_u64 >> 40) & 7)
        r1 = (r1 << 3) | (r1 >> 2)
        g1 = (g1 << 3) | (g1 >> 2)
        b1 = (b1 << 3) | (b1 >> 2)
        r2 = _clamp8((r2 << 3) | (r2 >> 2))
        g2 = _clamp8((g2 << 3) | (g2 >> 2))
        b2 = _clamp8((b2 << 3) | (b2 >> 2))
    else:
        r1 = ((color_u64 >> 60) & 0xF) * 17
        r2 = ((color_u64 >> 56) & 0xF) * 17
        g1 = ((color_u64 >> 52) & 0xF) * 17
        g2 = ((color_u64 >> 48) & 0xF) * 17
        b1 = ((color_u64 >> 44) & 0xF) * 17
        b2 = ((color_u64 >> 40) & 0xF) * 17

    mod1 = ETC1_MODIFIERS[t1]
    mod2 = ETC1_MODIFIERS[t2]

    for lx in range(4):
        for ly in range(4):
            bit_idx = lx * 4 + ly
            lsb = (color_u64 >> bit_idx) & 1
            msb = (color_u64 >> (bit_idx + 16)) & 1
            sel = (msb << 1) | lsb
            # ETC1 pixel selector order: 00 -> +small, 01 -> +big, 10 -> -small, 11 -> -big
            if (flip and ly < 2) or (not flip and lx < 2):
                m = mod1[sel]
                r, g, b = _clamp8(r1 + m), _clamp8(g1 + m), _clamp8(b1 + m)
            else:
                m = mod2[sel]
                r, g, b = _clamp8(r2 + m), _clamp8(g2 + m), _clamp8(b2 + m)
            if alpha_u64 is not None:
                a = ((alpha_u64 >> (bit_idx * 4)) & 0xF) * 17
            else:
                a = 255
            px[bx + lx, by + ly] = (r, g, b, a)


def decode_ctpk(data: bytes) -> Image.Image:
    assert data[:4] == b"CTPK"
    tex_off = struct.unpack_from("<I", data, 0x08)[0]
    _, _, _, fmt, w, h = struct.unpack_from("<IIIIHH", data, 0x20)
    tex = data[tex_off:]
    img = Image.new("RGBA", (w, h))
    px = img.load()

    if fmt in (12, 13):  # ETC1 / ETC1A4
        has_alpha = fmt == 13
        blk_sz = 16 if has_alpha else 8
        tiles_x = w >> 3
        pos = 0
        for ty in range(h >> 3):
            for tx in range(tiles_x):
                for sub in range(4):
                    bx = tx * 8 + (sub & 1) * 4
                    by = ty * 8 + (sub >> 1) * 4
                    if has_alpha:
                        a64, c64 = struct.unpack_from("<QQ", tex, pos)
                    else:
                        a64 = None
                        c64 = struct.unpack_from("<Q", tex, pos)[0]
                    pos += blk_sz
                    _decode_etc1_block(c64, a64, px, bx, by)
        return img

    tiles_x = w >> 3
    for y in range(h):
        ty, ly = y >> 3, y & 7
        for x in range(w):
            tx, lx = x >> 3, x & 7
            idx = (ty * tiles_x + tx) * 64 + morton_idx(lx, ly)
            if fmt == 0:  # RGBA8888
                o = idx * 4
                px[x, y] = (tex[o + 3], tex[o + 2], tex[o + 1], tex[o])
            elif fmt == 4:  # RGBA4444
                v = struct.unpack_from("<H", tex, idx * 2)[0]
                px[x, y] = (
                    ((v >> 12) & 0xF) * 17,
                    ((v >> 8) & 0xF) * 17,
                    ((v >> 4) & 0xF) * 17,
                    (v & 0xF) * 17,
                )
            elif fmt == 3:  # RGB565
                v = struct.unpack_from("<H", tex, idx * 2)[0]
                px[x, y] = (
                    (((v >> 11) & 0x1F) * 255) // 31,
                    (((v >> 5) & 0x3F) * 255) // 63,
                    ((v & 0x1F) * 255) // 31,
                    255,
                )
            else:
                raise ValueError(f"Unsupported CTPK fmt={fmt}")
    return img


def _encode_etc1_subblock_4x2(pixels: list[tuple[int, int, int]]) -> tuple[int, int, int, int, list[int]]:
    """Encode 8 RGB pixels into (r4, g4, b4, table_idx, selectors[8])."""
    n = len(pixels)
    ar = sum(p[0] for p in pixels) / n
    ag = sum(p[1] for p in pixels) / n
    ab = sum(p[2] for p in pixels) / n
    r4 = max(0, min(15, int(round(ar / 17.0))))
    g4 = max(0, min(15, int(round(ag / 17.0))))
    b4 = max(0, min(15, int(round(ab / 17.0))))
    br, bg, bb = r4 * 17, g4 * 17, b4 * 17

    best_err = 10**18
    best_t = 0
    best_sels = [0] * n
    for t_idx, mod in enumerate(ETC1_MODIFIERS):
        sels = []
        tot_err = 0
        for pr, pg, pb in pixels:
            be = 10**18
            bs = 0
            for s, m in enumerate(mod):
                dr = _clamp8(br + m) - pr
                dg = _clamp8(bg + m) - pg
                db = _clamp8(bb + m) - pb
                e = dr * dr + dg * dg + db * db
                if e < be:
                    be = e
                    bs = s
            sels.append(bs)
            tot_err += be
        if tot_err < best_err:
            best_err = tot_err
            best_t = t_idx
            best_sels = sels
    return r4, g4, b4, best_t, best_sels


def _encode_etc1a4_block(px, bx: int, by: int) -> tuple[int, int]:
    """Encode a 4x4 RGBA block into (alpha_u64, color_u64) using ETC1 individual mode (flip=1)."""
    alpha_u64 = 0
    top_px = []
    bot_px = []
    for lx in range(4):
        for ly in range(4):
            r, g, b, a = px[bx + lx, by + ly]
            bit_idx = lx * 4 + ly
            a4 = max(0, min(15, (a + 8) // 17))
            alpha_u64 |= a4 << (bit_idx * 4)
            if ly < 2:
                top_px.append((r, g, b))
            else:
                bot_px.append((r, g, b))

    # Only weight opaque pixels if block has mixed transparency
    r1, g1, b1, t1, s1 = _encode_etc1_subblock_4x2(top_px)
    r2, g2, b2, t2, s2 = _encode_etc1_subblock_4x2(bot_px)

    color_u64 = (
        (r1 << 60)
        | (r2 << 56)
        | (g1 << 52)
        | (g2 << 48)
        | (b1 << 44)
        | (b2 << 40)
        | (t1 << 37)
        | (t2 << 34)
        | (0 << 33)  # individual mode (diff=0)
        | (1 << 32)  # flip=1 (top 4x2, bottom 4x2)
    )
    i1 = 0
    i2 = 0
    for lx in range(4):
        for ly in range(4):
            bit_idx = lx * 4 + ly
            if ly < 2:
                sel = s1[i1]
                i1 += 1
            else:
                sel = s2[i2]
                i2 += 1
            if sel & 1:
                color_u64 |= 1 << bit_idx
            if sel & 2:
                color_u64 |= 1 << (bit_idx + 16)
    return alpha_u64, color_u64


def encode_ctpk(orig_data: bytes, img: Image.Image) -> bytes:
    assert orig_data[:4] == b"CTPK"
    tex_off = struct.unpack_from("<I", orig_data, 0x08)[0]
    _, _, _, fmt, w, h = struct.unpack_from("<IIIIHH", orig_data, 0x20)
    assert img.size == (w, h), f"Size mismatch: {img.size} != {(w, h)}"
    img = img.convert("RGBA")
    px = img.load()
    out = bytearray(orig_data)

    if fmt == 13:  # ETC1A4
        tiles_x = w >> 3
        pos = tex_off
        for ty in range(h >> 3):
            for tx in range(tiles_x):
                for sub in range(4):
                    bx = tx * 8 + (sub & 1) * 4
                    by = ty * 8 + (sub >> 1) * 4
                    a64, c64 = _encode_etc1a4_block(px, bx, by)
                    struct.pack_into("<QQ", out, pos, a64, c64)
                    pos += 16
        return bytes(out)

    tiles_x = w >> 3
    for y in range(h):
        ty, ly = y >> 3, y & 7
        for x in range(w):
            tx, lx = x >> 3, x & 7
            idx = (ty * tiles_x + tx) * 64 + morton_idx(lx, ly)
            r, g, b, a = px[x, y]
            if fmt == 0:
                o = tex_off + idx * 4
                out[o], out[o + 1], out[o + 2], out[o + 3] = a, b, g, r
            elif fmt == 4:
                v = (((r + 8) // 17) << 12) | (((g + 8) // 17) << 8) | (((b + 8) // 17) << 4) | ((a + 8) // 17)
                struct.pack_into("<H", out, tex_off + idx * 2, v)
            elif fmt == 3:
                v = (((r * 31) // 255) << 11) | (((g * 63) // 255) << 5) | ((b * 31) // 255)
                struct.pack_into("<H", out, tex_off + idx * 2, v)
            else:
                raise ValueError(f"Unsupported CTPK fmt={fmt}")
    return bytes(out)


if __name__ == "__main__":
    root = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl/extracted/pac_unpacked"
    out_dir = "/home/omar/.gemini/antigravity/brain/8227f81a-6160-4922-b01f-c46877880bba/scratch/audit"
    os.makedirs(out_dir, exist_ok=True)
    for pac, fn in [
        ("boot", "gameover.tga"),
        ("boot", "gamestart00.tga"),
        ("boot", "game_under01.tga"),
        ("boot", "result0.tga"),
        ("boot", "result1.tga"),
        ("boot", "result2.tga"),
        ("boot", "result3.tga"),
        ("boot", "talk_button00.tga"),
        ("esp_kokyuu", "kaihatu40.tga"),
        ("esp_yochi", "kaihatu20.tga"),
    ]:
        p = os.path.join(root, pac, fn)
        img = decode_ctpk(open(p, "rb").read()).rotate(-90, expand=True)
        bg = Image.new("RGBA", img.size, (40, 40, 48, 255))
        bg.paste(img, (0, 0), img)
        bg.save(os.path.join(out_dir, f"{pac}_{fn[:-4]}.png"))
        print(f"Decoded {pac}/{fn} -> {img.size}")
