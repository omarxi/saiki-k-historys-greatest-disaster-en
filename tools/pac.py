#!/usr/bin/env python3
"""Unpack and repack add\\x00 .pac archives."""

import os
import struct
from lzs import compress_lzs, decompress_lzs


def align_up(val: int, align: int = 32) -> int:
    return (val + align - 1) & ~(align - 1)


def repack_pac(orig_pac_path: str, replacements: dict[str, bytes], out_pac_path: str) -> None:
    """
    Repack a .pac archive, replacing specified inner files (uncompressed bytes)
    while preserving all other files, names, timestamps, and 32-byte alignment.
    """
    with open(orig_pac_path, "rb") as f:
        data = f.read()

    magic, ver, hdr_sz, ent_sz, count, total_sz = struct.unpack_from("<4sIIIII", data, 0)
    assert magic == b"add\x00", f"Invalid pac magic: {magic!r}"

    # Read existing entries
    entries = []
    for i in range(count):
        off, sz, unk, ts, name_off = struct.unpack_from("<IIIII", data, hdr_sz + i * ent_sz)
        end_name = data.index(b"\x00", name_off)
        name = data[name_off:end_name].decode("utf-8")
        blob = data[off : off + sz]
        entries.append((name, unk, ts, blob))

    # Build new header + entry table + name table
    # First entry offset in original:
    first_off = struct.unpack_from("<I", data, hdr_sz)[0] if count > 0 else hdr_sz
    out = bytearray(data[:first_off])

    cur_off = first_off
    for i, (name, unk, ts, orig_blob) in enumerate(entries):
        if name in replacements:
            raw = replacements[name]
            if orig_blob[:4] == b"LZS\x00":
                blob = compress_lzs(raw, name, orig_blob)
            else:
                blob = raw
        else:
            blob = orig_blob

        pad = cur_off - len(out)
        if pad > 0:
            out.extend(b"\x00" * pad)
        out.extend(blob)
        struct.pack_into("<II", out, hdr_sz + i * ent_sz, cur_off, len(blob))
        cur_off = align_up(len(out), 32)

    struct.pack_into("<I", out, 0x14, len(out))
    os.makedirs(os.path.dirname(out_pac_path), exist_ok=True)
    with open(out_pac_path, "wb") as f:
        f.write(out)
