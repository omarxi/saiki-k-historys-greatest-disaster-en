#!/usr/bin/env python3
"""Unpack all .pac archives and decompress LZS files."""

import glob
import os
import struct

ROMFS_DIR = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl/extracted/romfs"
OUT_DIR = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl/extracted/pac_unpacked"


def decompress_lzs(blob: bytes) -> bytes:
    magic, b0, b1, b2, b3, tok_off, lit_off, uncomp_sz, comp_sz, unk1, unk2 = struct.unpack_from(
        "<4s4B6I", blob, 0
    )
    assert magic == b"LZS\x00"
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


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    pacs = sorted(glob.glob(os.path.join(ROMFS_DIR, "*.pac")))
    total_files = 0
    lzs_count = 0
    for pac_path in pacs:
        pac_name = os.path.splitext(os.path.basename(pac_path))[0]
        with open(pac_path, "rb") as f:
            data = f.read()
        magic, ver, hdr_sz, ent_sz, count, total_sz = struct.unpack_from("<4sIIIII", data, 0)
        assert magic == b"add\x00", f"Bad pac {pac_path}"
        if count == 0:
            continue
        pac_out = os.path.join(OUT_DIR, pac_name)
        os.makedirs(pac_out, exist_ok=True)
        for i in range(count):
            off, sz, unk, ts, name_off = struct.unpack_from("<IIIII", data, hdr_sz + i * ent_sz)
            end_name = data.index(b"\x00", name_off)
            name = data[name_off:end_name].decode("utf-8", errors="replace")
            blob = data[off : off + sz]
            if blob[:4] == b"LZS\x00":
                blob = decompress_lzs(blob)
                lzs_count += 1
            out_path = os.path.join(pac_out, name)
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "wb") as out_f:
                out_f.write(blob)
            total_files += 1
    print(f"Unpacked {total_files} files ({lzs_count} LZS decompressed) from {len(pacs)} .pac archives")


if __name__ == "__main__":
    main()
