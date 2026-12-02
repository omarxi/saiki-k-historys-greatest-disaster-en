#!/usr/bin/env python3
"""Extract decrypted Partition 0 ExeFS and RomFS from a .3ds (NCSD/NCCH) file."""

import os
import struct
import sys

ROM_PATH = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl/saiki.3ds"
OUT_DIR = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl/extracted"


def extract_exefs(f, base_offset, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    f.seek(base_offset)
    hdr = f.read(0x200)
    for i in range(10):
        name_raw = hdr[i * 16 : i * 16 + 8]
        off, size = struct.unpack_from("<II", hdr, i * 16 + 8)
        if size == 0:
            continue
        name = name_raw.rstrip(b"\x00").decode("ascii", errors="replace")
        f.seek(base_offset + 0x200 + off)
        data = f.read(size)
        out_path = os.path.join(out_dir, name)
        with open(out_path, "wb") as out_f:
            out_f.write(data)
        print(f"ExeFS: {name} ({size} bytes)")


def align_up(val, align):
    return (val + align - 1) & ~(align - 1)


def extract_romfs(f, romfs_base, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    f.seek(romfs_base)
    ivfc = f.read(0x60)
    magic, magic_num = struct.unpack_from("<4sI", ivfc, 0)
    assert magic == b"IVFC" and magic_num == 0x10000, f"Bad IVFC: {magic} {magic_num:#x}"

    # Level 1, 2, 3 offsets/sizes in IVFC header:
    # 0x08: master_hash_size (4)
    # 0x0C: L1 logical_offset (8), hash_data_size (8), block_size_log2 (4) -> 20 bytes? Wait:
    # Actually 3DS IVFC header:
    # 0x00: "IVFC" (4), 0x10000 (4), MasterHashSize (4)
    # 0x0C: L1_offset (8), L1_size (8), L1_block_log2 (4), reserved (4) -> 24 bytes
    # 0x24: L2_offset (8), L2_size (8), L2_block_log2 (4), reserved (4) -> 24 bytes
    # 0x3C: L3_offset (8), L3_size (8), L3_block_log2 (4), reserved (4) -> 24 bytes
    # 0x54: reserved (4), optional_size (4)
    # Note: In 3DS RomFS, L3 data starts at align_up(0x60 + master_hash_size, 1 << L3_block_log2)
    # Let's check actual L3 header ("RomFS" or header_len == 0x28).
    master_hash_size = struct.unpack_from("<I", ivfc, 0x08)[0]
    l3_block_log2 = struct.unpack_from("<I", ivfc, 0x3C + 16)[0]
    block_size = 1 << l3_block_log2

    # Wait: in 3DS IVFC, L1/L2/L3 are stored sequentially after header+master_hash,
    # OR L3 starts after L1 and L2! Let's find L3 by checking RomFS header (0x28)
    # Usually L1_size + L2_size are rounded to block_size, and L3 is right after, OR L3 is at offset
    # Let's scan at block_size multiples if needed, or compute from L1/L2 sizes.
    l1_size = struct.unpack_from("<Q", ivfc, 0x0C + 8)[0]
    l2_size = struct.unpack_from("<Q", ivfc, 0x24 + 8)[0]
    l1_block = 1 << struct.unpack_from("<I", ivfc, 0x0C + 16)[0]
    l2_block = 1 << struct.unpack_from("<I", ivfc, 0x24 + 16)[0]

    # Standard 3DS RomFS layout:
    # Header (0x60) + MasterHash (master_hash_size), aligned to l3_block? Wait:
    # Actually L3 comes FIRST or LAST? In 3DS RomFS, L3 is at:
    # align_up(0x60 + master_hash_size, block_size) + align_up(l1_size, l1_block) + align_up(l2_size, l2_block)?
    # Let's check both!
    cand1 = align_up(0x60 + master_hash_size, block_size)
    cand2 = cand1 + align_up(l1_size, l1_block) + align_up(l2_size, l2_block)
    l3_offset = None
    for cand in (cand2, cand1):
        f.seek(romfs_base + cand)
        hdr = f.read(0x28)
        hdr_len = struct.unpack_from("<I", hdr, 0)[0]
        if hdr_len == 0x28:
            l3_offset = romfs_base + cand
            break
    if l3_offset is None:
        # Fallback: scan every 0x1000 bytes up to 16MB
        for off in range(0x1000, 0x1000000, 0x1000):
            f.seek(romfs_base + off)
            hdr = f.read(0x28)
            if struct.unpack_from("<I", hdr, 0)[0] == 0x28:
                # verify dir_hash_off == 0x28
                if struct.unpack_from("<I", hdr, 4)[0] == 0x28:
                    l3_offset = romfs_base + off
                    break
    assert l3_offset is not None, "Could not locate RomFS Level 3 header"
    print(f"RomFS L3 offset: {l3_offset:#x}")

    f.seek(l3_offset)
    hdr = f.read(0x28)
    (
        hdr_len,
        dir_hash_off,
        dir_hash_len,
        dir_meta_off,
        dir_meta_len,
        file_hash_off,
        file_hash_len,
        file_meta_off,
        file_meta_len,
        data_off,
    ) = struct.unpack("<10I", hdr)

    f.seek(l3_offset + dir_meta_off)
    dir_meta = f.read(dir_meta_len)
    f.seek(l3_offset + file_meta_off)
    file_meta = f.read(file_meta_len)

    EMPTY = 0xFFFFFFFF
    file_count = 0

    def walk_dir(dir_off, cur_path):
        nonlocal file_count
        parent, sibling, child_dir, child_file, hash_next, name_len = struct.unpack_from(
            "<6I", dir_meta, dir_off
        )
        name = dir_meta[dir_off + 24 : dir_off + 24 + name_len].decode("utf-16-le")
        full_dir = os.path.join(cur_path, name) if name else cur_path
        os.makedirs(full_dir, exist_ok=True)

        # Extract files in this directory
        foff = child_file
        while foff != EMPTY:
            (
                f_parent,
                f_sibling,
                f_data_off,
                f_data_len,
                f_hash_next,
                f_name_len,
            ) = struct.unpack_from("<IIQQII", file_meta, foff)
            fname = file_meta[foff + 32 : foff + 32 + f_name_len].decode("utf-16-le")
            out_file = os.path.join(full_dir, fname)
            f.seek(l3_offset + data_off + f_data_off)
            remaining = f_data_len
            with open(out_file, "wb") as out_f:
                while remaining > 0:
                    chunk = f.read(min(remaining, 4 * 1024 * 1024))
                    if not chunk:
                        break
                    out_f.write(chunk)
                    remaining -= len(chunk)
            file_count += 1
            foff = f_sibling

        # Recurse into child directories
        doff = child_dir
        while doff != EMPTY:
            walk_dir(doff, full_dir)
            _, doff, _, _, _, _ = struct.unpack_from("<6I", dir_meta, doff)

    walk_dir(0, out_dir)
    print(f"Extracted {file_count} files from RomFS to {out_dir}")


def main():
    with open(ROM_PATH, "rb") as f:
        ncsd = f.read(0x200)
        part0_off, part0_sz = struct.unpack_from("<II", ncsd, 0x120)
        part0_base = part0_off * 0x200
        f.seek(part0_base)
        ncch = f.read(0x200)
        title_id = struct.unpack_from("<Q", ncch, 0x108)[0]
        print(f"Title ID: {title_id:016X}")
        exefs_off, exefs_sz = struct.unpack_from("<II", ncch, 0x1A0)
        romfs_off, romfs_sz = struct.unpack_from("<II", ncch, 0x1B0)

        extract_exefs(f, part0_base + exefs_off * 0x200, os.path.join(OUT_DIR, "exefs"))
        extract_romfs(f, part0_base + romfs_off * 0x200, os.path.join(OUT_DIR, "romfs"))


if __name__ == "__main__":
    main()
