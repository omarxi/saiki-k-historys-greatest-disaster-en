#!/usr/bin/env python3
"""Parse and rebuild FTXT (.ftx) text table files with full Telepathy scratch-off & red-highlight tag support."""

import struct


def extract_leading_controls(words: list[int]) -> list[int]:
    """Return ONLY true leading header controls at the start of an FTXT entry:
    - 0xF1XX <param> (2 words: speaker/bubble type)
    - 0xF4XX         (1 word: portrait/expression)
    - 0xF5XX         (1 word: voice/SFX cue)
    Inline formatting tags (0xF2XX <param>, 0xF3XX) are NEVER consumed here!
    """
    ctrl = []
    j = 0
    while j < len(words):
        w = words[j]
        if (w & 0xFF00) == 0xF100 and j + 1 < len(words):
            ctrl.extend([w, words[j + 1]])
            j += 2
        elif (w & 0xFF00) in (0xF400, 0xF500):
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


def strip_tags(text: str) -> str:
    """Remove [[, ]], {{, }} inline formatting markers."""
    return text.replace("[[", "").replace("]]", "").replace("{{", "").replace("}}", "")


def _parse_tagged_chars(text: str) -> list[tuple[str, bool, bool]]:
    """Parse text with [[...]] (scratch-off) and {{...}} (red highlight) into [(ch, scratch, red), ...]."""
    out: list[tuple[str, bool, bool]] = []
    in_s = False
    in_r = False
    i = 0
    n = len(text)
    repl_map = {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2014": "-",
        "\u2013": "-",
        "\u2026": "...",
        "\uff5e": "~",
    }
    while i < n:
        pair = text[i : i + 2]
        if pair == "[[":
            assert not in_s, f"Nested [[ in: {text!r}"
            in_s = True
            i += 2
        elif pair == "]]":
            assert in_s, f"Unmatched ]] in: {text!r}"
            in_s = False
            i += 2
        elif pair == "{{":
            assert not in_r, f"Nested {{{{ in: {text!r}"
            in_r = True
            i += 2
        elif pair == "}}":
            assert in_r, f"Unmatched }}}} in: {text!r}"
            in_r = False
            i += 2
        else:
            ch = text[i]
            mapped = repl_map.get(ch, ch)
            for mc in mapped:
                out.append((mc, in_s, in_r))
            i += 1
    assert not in_s, f"Unclosed [[ in: {text!r}"
    assert not in_r, f"Unclosed {{{{ in: {text!r}"
    return out


def _emit_tagged_line(tokens: list[tuple[str, bool, bool]]) -> str:
    """Re-serialize a single wrapped line of (ch, scratch, red) with cleanly closed tags."""
    out: list[str] = []
    cur_s = False
    cur_r = False
    for ch, s, r in tokens:
        # Close tags that turned off (reverse nesting order: red inside scratch)
        if cur_r and not r:
            out.append("}}")
            cur_r = False
        if cur_s and not s:
            if cur_r:
                out.append("}}")
                out.append("]]")
                out.append("{{")
            else:
                out.append("]]")
            cur_s = False
        # Open tags that turned on
        if s and not cur_s:
            if cur_r:
                out.append("}}")
                out.append("[[")
                out.append("{{")
            else:
                out.append("[[")
            cur_s = True
        if r and not cur_r:
            out.append("{{")
            cur_r = True
        out.append(ch)
    if cur_r:
        out.append("}}")
    if cur_s:
        out.append("]]")
    return "".join(out)


def wrap_text(
    text: str,
    fnt,
    charmap: dict[str, int],
    max_px: int = 230,
    char_spacing: float = -1.0,
) -> str:
    """Word-wrap text (preserving [[...]] scratch-off and {{...}} red-highlight spans cleanly across line breaks)."""
    tokens = _parse_tagged_chars(text)
    delta = int(round(1 + char_spacing))

    def char_w(ch: str) -> int:
        return max(1, fnt.get_width(charmap.get(ch, charmap["?"])) + delta)

    space_w = char_w(" ")

    # Split tokens into paragraphs on '\n'
    paras: list[list[tuple[str, bool, bool]]] = [[]]
    for tok in tokens:
        if tok[0] == "\n":
            paras.append([])
        else:
            paras[-1].append(tok)

    out_lines: list[str] = []
    for para in paras:
        # Split paragraph into words separated by space tokens, keeping each space token to preserve tags inside spans
        words: list[tuple[tuple[str, bool, bool] | None, list[tuple[str, bool, bool]]]] = []
        cur_word: list[tuple[str, bool, bool]] = []
        pending_sp: tuple[str, bool, bool] | None = None
        for tok in para:
            if tok[0] == " ":
                if cur_word:
                    words.append((pending_sp, cur_word))
                    cur_word = []
                pending_sp = tok
            else:
                cur_word.append(tok)
        if cur_word:
            words.append((pending_sp, cur_word))

        cur_line: list[tuple[str, bool, bool]] = []
        cur_w = 0
        for sp_tok, word in words:
            ww = sum(char_w(t[0]) for t in word)
            if ww > max_px:
                if cur_line:
                    out_lines.append(_emit_tagged_line(cur_line))
                    cur_line = []
                    cur_w = 0
                piece: list[tuple[str, bool, bool]] = []
                pw = 0
                for tok in word:
                    cw = char_w(tok[0])
                    if piece and pw + cw > max_px:
                        out_lines.append(_emit_tagged_line(piece))
                        piece = [tok]
                        pw = cw
                    else:
                        piece.append(tok)
                        pw += cw
                cur_line = piece
                cur_w = pw
            elif not cur_line:
                cur_line = list(word)
                cur_w = ww
            elif cur_w + space_w + ww <= max_px:
                # Preserve scratch/red state on separating space ONLY if both sides share it
                sp_s = cur_line[-1][1] and word[0][1] and (sp_tok[1] if sp_tok else False)
                sp_r = cur_line[-1][2] and word[0][2] and (sp_tok[2] if sp_tok else False)
                cur_line.append((" ", sp_s, sp_r))
                cur_line.extend(word)
                cur_w += space_w + ww
            else:
                out_lines.append(_emit_tagged_line(cur_line))
                cur_line = list(word)
                cur_w = ww
        if cur_line:
            out_lines.append(_emit_tagged_line(cur_line))
    return "\n".join(out_lines)


def encode_text(text: str, charmap: dict[str, int]) -> list[int]:
    """Encode text with [[...]] (0xF241 0x0000 .. 0xF361) and {{...}} (0xF25A 0x0000 .. 0xF37A) into FTXT words."""
    res: list[int] = []
    in_s = False
    in_r = False
    hidden_count = 0
    i = 0
    n = len(text)
    while i < n:
        pair = text[i : i + 2]
        if pair == "[[":
            assert not in_s, f"Nested [[ in encode_text: {text!r}"
            res.extend([0xF241, 0x0000])
            in_s = True
            i += 2
        elif pair == "]]":
            assert in_s, f"Unmatched ]] in encode_text: {text!r}"
            res.append(0xF361)
            in_s = False
            i += 2
        elif pair == "{{":
            assert not in_r, f"Nested {{{{ in encode_text: {text!r}"
            res.extend([0xF25A, 0x0000])
            in_r = True
            i += 2
        elif pair == "}}":
            assert in_r, f"Unmatched }}}} in encode_text: {text!r}"
            res.append(0xF37A)
            in_r = False
            i += 2
        else:
            ch = text[i]
            if ch == "\n":
                res.append(0xF00A)
            elif ch in charmap:
                res.append(charmap[ch])
                if in_s:
                    hidden_count += 1
            else:
                res.append(charmap.get("?", 0x01))
                if in_s:
                    hidden_count += 1
            i += 1
    assert not in_s, f"Unclosed [[ in encode_text: {text!r}"
    assert not in_r, f"Unclosed {{{{ in encode_text: {text!r}"
    assert hidden_count <= 120, f"Too many hidden scratch chars ({hidden_count} > 120): {text!r}"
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
        self,
        idx: int,
        new_text: str,
        fnt,
        charmap: dict[str, int],
        max_px: int = 230,
        char_spacing: float = -1.0,
    ) -> None:
        if idx < 0 or idx >= self.count or self.entries[idx] is None:
            return
        ctrl = extract_leading_controls(self.entries[idx])
        wrapped = wrap_text(new_text, fnt, charmap, max_px=max_px, char_spacing=char_spacing)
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
