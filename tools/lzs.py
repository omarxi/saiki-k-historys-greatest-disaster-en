#!/usr/bin/env python3
"""LZS\x00 compression and decompression for Saiki Kusuo no Psi-nan 3DS."""

import struct


def decompress_lzs(blob: bytes) -> bytes:
    magic, b0, b1, b2, b3, tok_off, lit_off, uncomp_sz, comp_sz, unk1, unk2 = struct.unpack_from(
        "<4s4B6I", blob, 0
    )
    assert magic == b"LZS\x00", f"Invalid LZS magic: {magic!r}"
    len_bits = b0
    len_mask = (1 << len_bits) - 1

    tp = tok_off
    lp = lit_off
    out = bytearray()
    while len(out) < uncomp_sz:
        flags = struct.unpack_from("<H", blob, tp)[0]
        tp += 2
        for bit in range(16):
            if len(out) >= uncomp_sz:
                break
            if (flags >> bit) & 1:
                out.append(blob[lp])
                lp += 1
            else:
                word = struct.unpack_from("<H", blob, tp)[0]
                tp += 2
                length = (word & len_mask) + 2
                dist = word >> len_bits
                for _ in range(length):
                    out.append(out[-dist])
    return bytes(out)


def compress_lzs(raw: bytes, inner_name: str, orig_blob: bytes | None = None) -> bytes:
    """Compress raw bytes into LZS\\x00 format (5-bit length, 11-bit distance)."""
    len_bits = 5
    max_len = (1 << len_bits) + 1  # 33
    max_dist = (1 << (16 - len_bits)) - 1  # 2047

    n = len(raw)
    tokens = bytearray()
    literals = bytearray()

    # Hash-chain LZSS matcher on 2-byte prefixes (since min match length = 2)
    head = {}
    pos = 0

    while pos < n:
        flags = 0
        flag_pos = len(tokens)
        tokens.extend(b"\x00\x00")
        for bit in range(16):
            if pos >= n:
                break
            best_len = 0
            best_dist = 0
            if pos + 1 < n:
                key = raw[pos : pos + 2]
                cands = head.get(key)
                if cands:
                    # Check most recent candidates (up to 32)
                    for prev in reversed(cands[-32:]):
                        dist = pos - prev
                        if dist > max_dist:
                            break
                        # Compute match length
                        ml = 2
                        limit = min(max_len, n - pos)
                        while ml < limit and raw[prev + ml] == raw[pos + ml]:
                            ml += 1
                        if ml > best_len:
                            best_len = ml
                            best_dist = dist
                            if best_len == max_len:
                                break
            if best_len >= 2:
                # Encode match (flag bit = 0)
                word = (best_dist << len_bits) | (best_len - 2)
                tokens.extend(struct.pack("<H", word))
                # Insert intermediate positions into hash
                for k in range(best_len):
                    if pos + k + 1 < n:
                        hk = raw[pos + k : pos + k + 2]
                        lst = head.setdefault(hk, [])
                        lst.append(pos + k)
                        if len(lst) > 64:
                            del lst[:32]
                pos += best_len
            else:
                # Encode literal (flag bit = 1)
                flags |= 1 << bit
                literals.append(raw[pos])
                if pos + 1 < n:
                    hk = raw[pos : pos + 2]
                    lst = head.setdefault(hk, [])
                    lst.append(pos)
                    if len(lst) > 64:
                        del lst[:32]
                pos += 1
        struct.pack_into("<H", tokens, flag_pos, flags)

    # Build header matching original layout
    if orig_blob is not None and orig_blob[:4] == b"LZS\x00":
        tok_off = struct.unpack_from("<I", orig_blob, 0x08)[0]
        hdr_prefix = bytearray(orig_blob[:tok_off])
    else:
        name_bytes = inner_name.encode("utf-8") + b"\x00"
        tok_off = (0x20 + len(name_bytes) + 3) & ~3
        hdr_prefix = bytearray(tok_off)
        hdr_prefix[0:8] = b"LZS\x00\x05\x05\x08\x00"
        struct.pack_into("<I", hdr_prefix, 0x08, tok_off)
        struct.pack_into("<I", hdr_prefix, 0x18, 0x200)
        hdr_prefix[0x20 : 0x20 + len(name_bytes)] = name_bytes

    lit_off = tok_off + len(tokens)
    comp_sz = lit_off + len(literals)
    struct.pack_into("<III", hdr_prefix, 0x0C, lit_off, n, comp_sz)
    return bytes(hdr_prefix) + bytes(tokens) + bytes(literals)


if __name__ == "__main__":
    # Self-test on boot.pac files
    with open("/home/omar/.gemini/antigravity/scratch/saiki-k-tl/extracted/romfs/boot.pac", "rb") as f:
        data = f.read()
    magic, ver, hdr_sz, ent_sz, count, total_sz = struct.unpack_from("<4sIIIII", data, 0)
    for i in range(count):
        off, sz, unk, ts, name_off = struct.unpack_from("<IIIII", data, hdr_sz + i * ent_sz)
        end_name = data.index(b"\x00", name_off)
        name = data[name_off:end_name].decode("utf-8")
        blob = data[off : off + sz]
        if blob[:4] == b"LZS\x00":
            dec = decompress_lzs(blob)
            recomp = compress_lzs(dec, name, blob)
            dec2 = decompress_lzs(recomp)
            assert dec == dec2, f"Mismatch on {name}"
    print(f"LZS round-trip test PASSED on all LZS entries in boot.pac!")
