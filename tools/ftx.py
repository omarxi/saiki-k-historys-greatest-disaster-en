#!/usr/bin/env python3
"""Parse and rebuild FTXT (.ftx) text table files."""

import struct


def extract_leading_controls(words: list[int]) -> list[int]:
    """Return leading control words at the start of an FTXT entry."""
    ctrl = []
    j = 0
    while j < len(words):
        w = words[j]
        if (w & 0xFF00) == 0xF100 and j + 1 < len(words):
            ctrl.extend([w, words[j + 1]])
            j += 2
        elif (w & 0xFF00) in (0xF200, 0xF300, 0xF400, 0xF500):
            ctrl.append(w)
            j += 1
        else:
            break
    return ctrl


def get_entry_speaker(words: list[int]) -> int:
    """Return speaker ID if entry has 0xf100 <spk>, else -1."""
    if len(words) >= 2 and words[0] == 0xF100:
        return words[1]
    return -1


def wrap_text(text: str, fnt, charmap: dict[str, int], max_px: int = 230) -> str:
    """Word-wrap text to fit within max_px using fnt glyph widths."""
    # Normalize unsupported punctuation
    text = (
        text.replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u2026", "...")
        .replace("\uff5e", "~")
    )
    out_lines = []
    space_w = fnt.get_width(charmap[" "])

    def char_w(ch: str) -> int:
        return fnt.get_width(charmap.get(ch, charmap["?"]))

    for para in text.split("\n"):
        words = para.split(" ")
        cur_line = ""
        cur_w = 0
        for word in words:
            if not word:
                continue
            ww = sum(char_w(ch) for ch in word)
            if ww > max_px:
                if cur_line:
                    out_lines.append(cur_line)
                    cur_line = ""
                    cur_w = 0
                piece = ""
                pw = 0
                for ch in word:
                    cw = char_w(ch)
                    if piece and pw + cw > max_px:
                        out_lines.append(piece)
                        piece = ch
                        pw = cw
                    else:
                        piece += ch
                        pw += cw
                cur_line = piece
                cur_w = pw
            elif cur_line == "":
                cur_line = word
                cur_w = ww
            elif cur_w + space_w + ww <= max_px:
                cur_line += " " + word
                cur_w += space_w + ww
            else:
                out_lines.append(cur_line)
                cur_line = word
                cur_w = ww
        if cur_line:
            out_lines.append(cur_line)
    return "\n".join(out_lines)


def encode_text(text: str, charmap: dict[str, int]) -> list[int]:
    res = []
    for ch in text:
        if ch == "\n":
            res.append(0xF00A)
        elif ch in charmap:
            res.append(charmap[ch])
        else:
            res.append(charmap.get("?", 0x01))
    return res


class FtxFile:
    def __init__(self, data: bytes):
        self.raw = data
        assert data[:4] == b"FTXT"
        self.count = struct.unpack_from("<I", data, 0x08)[0]
        self.tbl_off = struct.unpack_from("<I", data, 0x24)[0]
        self.txt_off = struct.unpack_from("<I", data, 0x28)[0]
        self.offsets = list(struct.unpack_from(f"<{self.count}i", data, self.tbl_off))
        self.entries: list[list[int] | None] = []
        for o in self.offsets:
            if o < 0:
                self.entries.append(None)
                continue
            pos = self.txt_off + o
            words = []
            while pos + 1 < len(data):
                w = struct.unpack_from("<H", data, pos)[0]
                pos += 2
                if w == 0xFFFF:
                    break
                words.append(w)
            self.entries.append(words)

    def replace_entry_text(
        self, idx: int, new_text: str, fnt, charmap: dict[str, int], max_px: int = 230
    ) -> None:
        if idx < 0 or idx >= self.count or self.entries[idx] is None:
            return
        ctrl = extract_leading_controls(self.entries[idx])
        wrapped = wrap_text(new_text, fnt, charmap, max_px=max_px)
        self.entries[idx] = ctrl + encode_text(wrapped, charmap)

    def to_bytes(self) -> bytes:
        hdr = bytearray(self.raw[: self.txt_off])
        txt_buf = bytearray()
        new_offs = []
        for ent in self.entries:
            if ent is None:
                new_offs.append(-1)
            else:
                new_offs.append(len(txt_buf))
                for w in ent:
                    txt_buf.extend(struct.pack("<H", w))
                txt_buf.extend(b"\xff\xff")
        for i, o in enumerate(new_offs):
            struct.pack_into("<i", hdr, self.tbl_off + i * 4, o)
        struct.pack_into("<I", hdr, 0x1C, len(txt_buf))
        return bytes(hdr) + bytes(txt_buf)
