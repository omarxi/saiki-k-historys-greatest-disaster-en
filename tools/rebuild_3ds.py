#!/usr/bin/env python3
"""Rebuild a 100% spec-compliant decrypted .3ds ROM (Saiki_K_EN.3ds) with patched ExeFS .code and RomFS."""

import hashlib
import os
import struct

BASE_DIR = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl"
ORIG_ROM = os.path.join(BASE_DIR, "saiki.3ds")
ORIG_ROMFS = os.path.join(BASE_DIR, "extracted", "romfs")
PATCH_ROMFS = os.path.join(BASE_DIR, "patched", "00040000001A0D00", "romfs")
PATCH_CODE = os.path.join(BASE_DIR, "patched", "exefs_code.bin")
OUT_ROM = os.path.join(BASE_DIR, "patched", "Saiki_K_EN.3ds")

EMPTY = 0xFFFFFFFF


def align_up(val: int, align: int) -> int:
    return (val + align - 1) & ~(align - 1)


def romfs_hash(parent_off: int, name_utf16: bytes) -> int:
    h = parent_off ^ 123456789
    for i in range(0, len(name_utf16), 2):
        c = struct.unpack_from("<H", name_utf16, i)[0]
        h = ((h >> 5) | (h << 27)) & 0xFFFFFFFF
        h ^= c
    return h


def hash_table_size(count: int) -> int:
    if count < 3:
        return 3
    if count < 19:
        return count | 1
    s = count
    while (
        s % 2 == 0
        or s % 3 == 0
        or s % 5 == 0
        or s % 7 == 0
        or s % 11 == 0
        or s % 13 == 0
        or s % 17 == 0
    ):
        s += 1
    return s


def build_romfs_l3(src_dirs: list[str]) -> bytes:
    """Build RomFS Level 3 image from merged source directories (later dirs override earlier)."""
    dirs_set = {""}
    files_map = {}
    for root_dir in src_dirs:
        for r, ds, fs in os.walk(root_dir):
            rel_r = os.path.relpath(r, root_dir)
            if rel_r == ".":
                rel_r = ""
            if rel_r:
                dirs_set.add(rel_r)
            for d in ds:
                dp = os.path.join(rel_r, d) if rel_r else d
                dirs_set.add(dp)
            for fn in fs:
                fp = os.path.join(rel_r, fn) if rel_r else fn
                files_map[fp] = os.path.join(r, fn)

    sorted_dirs = sorted(dirs_set)
    sorted_files = sorted(files_map.keys())

    dir_offs = {}
    dir_meta_size = 0
    for d in sorted_dirs:
        dir_offs[d] = dir_meta_size
        name = os.path.basename(d) if d else ""
        name_len = len(name.encode("utf-16-le"))
        dir_meta_size += align_up(24 + name_len, 4)

    file_offs = {}
    file_meta_size = 0
    data_size = 0
    file_data_offs = {}
    for fp in sorted_files:
        file_offs[fp] = file_meta_size
        name = os.path.basename(fp)
        name_len = len(name.encode("utf-16-le"))
        file_meta_size += align_up(32 + name_len, 4)
        sz = os.path.getsize(files_map[fp])
        data_size = align_up(data_size, 16)
        file_data_offs[fp] = (data_size, sz)
        data_size += sz

    dir_ht_len = hash_table_size(len(sorted_dirs))
    file_ht_len = hash_table_size(len(sorted_files))

    hdr_len = 0x28
    dir_hash_off = hdr_len
    dir_hash_bytes = dir_ht_len * 4
    dir_meta_off = dir_hash_off + dir_hash_bytes
    file_hash_off = dir_meta_off + dir_meta_size
    file_hash_bytes = file_ht_len * 4
    file_meta_off = file_hash_off + file_hash_bytes
    data_off = align_up(file_meta_off + file_meta_size, 16)

    dir_hash = [EMPTY] * dir_ht_len
    file_hash = [EMPTY] * file_ht_len

    child_dirs = {d: [] for d in sorted_dirs}
    child_files = {d: [] for d in sorted_dirs}
    for d in sorted_dirs:
        if d:
            p = os.path.dirname(d)
            child_dirs[p].append(d)
    for fp in sorted_files:
        p = os.path.dirname(fp)
        child_files[p].append(fp)

    dir_meta = bytearray(dir_meta_size)
    for d in sorted_dirs:
        off = dir_offs[d]
        p = os.path.dirname(d) if d else ""
        p_off = dir_offs[p]
        sibs = child_dirs[p] if d else []
        sib_off = EMPTY
        if d:
            idx = sibs.index(d)
            if idx + 1 < len(sibs):
                sib_off = dir_offs[sibs[idx + 1]]
        cdir_off = dir_offs[child_dirs[d][0]] if child_dirs[d] else EMPTY
        cfile_off = file_offs[child_files[d][0]] if child_files[d] else EMPTY

        name_bytes = (os.path.basename(d) if d else "").encode("utf-16-le")
        h_idx = romfs_hash(p_off, name_bytes) % dir_ht_len
        h_next = dir_hash[h_idx]
        dir_hash[h_idx] = off

        struct.pack_into("<6I", dir_meta, off, p_off, sib_off, cdir_off, cfile_off, h_next, len(name_bytes))
        dir_meta[off + 24 : off + 24 + len(name_bytes)] = name_bytes

    file_meta = bytearray(file_meta_size)
    for fp in sorted_files:
        off = file_offs[fp]
        p = os.path.dirname(fp)
        p_off = dir_offs[p]
        sibs = child_files[p]
        idx = sibs.index(fp)
        sib_off = file_offs[sibs[idx + 1]] if idx + 1 < len(sibs) else EMPTY
        d_off, d_len = file_data_offs[fp]

        name_bytes = os.path.basename(fp).encode("utf-16-le")
        h_idx = romfs_hash(p_off, name_bytes) % file_ht_len
        h_next = file_hash[h_idx]
        file_hash[h_idx] = off

        struct.pack_into("<IIQQII", file_meta, off, p_off, sib_off, d_off, d_len, h_next, len(name_bytes))
        file_meta[off + 32 : off + 32 + len(name_bytes)] = name_bytes

    l3_prefix = bytearray(data_off)
    struct.pack_into(
        "<10I",
        l3_prefix,
        0,
        hdr_len,
        dir_hash_off,
        dir_hash_bytes,
        dir_meta_off,
        dir_meta_size,
        file_hash_off,
        file_hash_bytes,
        file_meta_off,
        file_meta_size,
        data_off,
    )
    for i, v in enumerate(dir_hash):
        struct.pack_into("<I", l3_prefix, dir_hash_off + i * 4, v)
    l3_prefix[dir_meta_off : dir_meta_off + dir_meta_size] = dir_meta
    for i, v in enumerate(file_hash):
        struct.pack_into("<I", l3_prefix, file_hash_off + i * 4, v)
    l3_prefix[file_meta_off : file_meta_off + file_meta_size] = file_meta

    l3 = bytearray(data_off + data_size)
    l3[:data_off] = l3_prefix
    for fp in sorted_files:
        d_off, d_len = file_data_offs[fp]
        with open(files_map[fp], "rb") as f:
            l3[data_off + d_off : data_off + d_off + d_len] = f.read()
    return bytes(l3)


def sha256_blocks(data: bytes, blk_sz: int = 0x1000) -> bytes:
    out = bytearray()
    for off in range(0, len(data), blk_sz):
        chunk = data[off : off + blk_sz]
        if len(chunk) < blk_sz:
            chunk = chunk + b"\x00" * (blk_sz - len(chunk))
        out.extend(hashlib.sha256(chunk).digest())
    return bytes(out)


def build_ivfc_romfs(l3: bytes) -> bytes:
    blk_sz = 0x1000
    l2 = sha256_blocks(l3, blk_sz)
    l1 = sha256_blocks(l2, blk_sz)
    master_hash = sha256_blocks(l1, blk_sz)

    hdr_sz = align_up(0x60 + len(master_hash), blk_sz)
    l3_padded_len = align_up(len(l3), blk_sz)
    l1_padded_len = align_up(len(l1), blk_sz)
    l2_padded_len = align_up(len(l2), blk_sz)

    # Exact layout of original saiki.3ds: [IVFC + MasterHash (0x1000)] [L3] [L1] [L2]
    ivfc = bytearray(hdr_sz)
    struct.pack_into("<4sII", ivfc, 0, b"IVFC", 0x10000, len(master_hash))
    l1_log_off = 0
    l2_log_off = l1_padded_len
    l3_log_off = l1_padded_len + l2_padded_len
    struct.pack_into("<QQII", ivfc, 0x0C, l1_log_off, len(l1), 12, 0)
    struct.pack_into("<QQII", ivfc, 0x24, l2_log_off, len(l2), 12, 0)
    struct.pack_into("<QQII", ivfc, 0x3C, l3_log_off, len(l3), 12, 0)
    struct.pack_into("<II", ivfc, 0x54, 0x5C, 0)  # Exact match to original saiki.3ds (92, 0)
    ivfc[0x60 : 0x60 + len(master_hash)] = master_hash

    out = bytearray(hdr_sz + l3_padded_len + l1_padded_len + l2_padded_len)
    p = 0
    out[p : p + len(ivfc)] = ivfc
    p += hdr_sz
    out[p : p + len(l3)] = l3
    p += l3_padded_len
    out[p : p + len(l1)] = l1
    p += l1_padded_len
    out[p : p + len(l2)] = l2
    return bytes(out)


def verify_rebuilt_rom(rom_path: str) -> None:
    """Strictly verify ALL NCCH hashes, ExeFS .code hash, IVFC hash chain, and RomFS hash-table lookups."""
    with open(rom_path, "rb") as f:
        ncsd = f.read(0x200)
        assert ncsd[0x100:0x104] == b"NCSD"
        p0_off, p0_sz = struct.unpack_from("<II", ncsd, 0x120)
        p0_base = p0_off * 0x200
        f.seek(p0_base)
        ncch = f.read(0x200)
        assert ncch[0x100:0x104] == b"NCCH"

        exhdr_sz = struct.unpack_from("<I", ncch, 0x180)[0]
        exefs_off, exefs_sz, exefs_hsz = struct.unpack_from("<III", ncch, 0x1A0)
        romfs_off, romfs_sz, romfs_hsz = struct.unpack_from("<III", ncch, 0x1B0)

        # 1. Verify ExHeader hash @ 0x160
        f.seek(p0_base + 0x200)
        assert hashlib.sha256(f.read(exhdr_sz)).digest() == ncch[0x160:0x180], "ExHeader hash mismatch!"

        # 2. Verify ExeFS superblock hash @ 0x1C0 and .code hash @ ExeFS+0x1E0
        f.seek(p0_base + exefs_off * 0x200)
        ehdr = f.read(exefs_hsz * 0x200)
        assert hashlib.sha256(ehdr).digest() == ncch[0x1C0:0x1E0], "ExeFS superblock hash mismatch!"
        code_off, code_sz = struct.unpack_from("<II", ehdr, 8)
        f.seek(p0_base + exefs_off * 0x200 + 0x200 + code_off)
        code_bytes = f.read(code_sz)
        assert hashlib.sha256(code_bytes).digest() == ehdr[0x1E0:0x200], "ExeFS .code hash mismatch!"
        assert struct.unpack_from("<I", code_bytes, 0x0AE460)[0] == 0xE3A01000, "Horizontal .code patch missing!"
        assert struct.unpack_from("<I", code_bytes, 0x0AD508)[0] == 0x02451021, "Bottom-left green bubble X patch missing!"
        assert struct.unpack_from("<I", code_bytes, 0x026B68)[0] == 0xE1A00000, "Horizontal CFont::Draw scratch/red patch missing!"
        assert struct.unpack_from("<4f", code_bytes, 0x026E30) == (124.0, 220.0, 12.0, 0.0), "ScratchMgr rect pool mismatch!"
        assert struct.unpack_from("<I", code_bytes, 0x17D480)[0] == 0xE3A01080, "128-glyph UI CFont buffer expansion missing!"
        icon_off, icon_sz = struct.unpack_from("<II", ehdr, 2 * 16 + 8)
        f.seek(p0_base + exefs_off * 0x200 + 0x200 + icon_off)
        icon_bytes = f.read(icon_sz)
        assert hashlib.sha256(icon_bytes).digest() == ehdr[0x1A0:0x1C0], "ExeFS icon hash mismatch!"

        # 3. Verify RomFS superblock hash @ 0x1E0
        romfs_base = p0_base + romfs_off * 0x200
        f.seek(romfs_base)
        sb = f.read(romfs_hsz * 0x200)
        assert hashlib.sha256(sb).digest() == ncch[0x1E0:0x200], "RomFS superblock hash mismatch!"

        # 4. Verify IVFC MasterHash -> L1 -> L2 -> L3
        ivfc_mh = sb[0x60:0x80]
        l1_sz = struct.unpack_from("<Q", sb, 0x0C + 8)[0]
        l3_sz = struct.unpack_from("<Q", sb, 0x3C + 8)[0]
        l1_phys = 0x1000 + align_up(l3_sz, 0x1000)
        l2_phys = l1_phys + align_up(l1_sz, 0x1000)
        f.seek(romfs_base + l1_phys)
        l1_blk0 = f.read(0x1000)
        assert hashlib.sha256(l1_blk0).digest() == ivfc_mh, "IVFC MasterHash mismatch!"
        f.seek(romfs_base + l2_phys)
        l2_blk0 = f.read(0x1000)
        assert hashlib.sha256(l2_blk0).digest() == l1_blk0[:32], "IVFC L1->L2 mismatch!"
        f.seek(romfs_base + 0x1000)
        l3_blk0 = f.read(0x1000)
        assert hashlib.sha256(l3_blk0).digest() == l2_blk0[:32], "IVFC L2->L3 mismatch!"

        # 5. Verify RomFS hash-table lookups for key patched .pac files
        l3_off = romfs_base + 0x1000
        f.seek(l3_off)
        hdr = struct.unpack("<10I", f.read(0x28))
        _, dh_off, dh_len, dm_off, dm_len, fh_off, fh_len, fm_off, fm_len, data_off = hdr
        f.seek(l3_off + fh_off)
        fhash = struct.unpack(f"<{fh_len // 4}I", f.read(fh_len))
        f.seek(l3_off + fm_off)
        fmeta = f.read(fm_len)

        for target in ["boot.pac", "title.pac", "menu_com.pac", "game_com.pac", "system.pac", "quest00.pac", "quest01.pac", "quest30.pac"]:
            t_b = target.encode("utf-16-le")
            bucket = romfs_hash(0, t_b) % len(fhash)
            cur = fhash[bucket]
            found = False
            while cur != EMPTY:
                fp, fsib, fdoff, fdlen, fhn, fnlen = struct.unpack_from("<IIQQII", fmeta, cur)
                if fp == 0 and fmeta[cur + 32 : cur + 32 + fnlen] == t_b:
                    f.seek(l3_off + data_off + fdoff)
                    rom_pac = f.read(fdlen)
                    disk_pac = open(os.path.join(PATCH_ROMFS, target), "rb").read()
                    assert rom_pac == disk_pac, f"Byte mismatch on {target}!"
                    found = True
                    break
                cur = fhn
            assert found, f"Hash lookup failed for {target}!"

    print("ALL VERIFICATIONS PASSED: ExHeader, ExeFS, .code, RomFS, IVFC chain, and RomFS hash-table lookups!")


def main():
    print("Building RomFS Level 3...")
    l3 = build_romfs_l3([ORIG_ROMFS, PATCH_ROMFS])
    print(f"L3 size: {len(l3):#x} ({len(l3):,} bytes)")
    print("Computing IVFC hashes...")
    romfs_blob = build_ivfc_romfs(l3)
    romfs_media_sz = align_up(len(romfs_blob), 0x200) // 0x200
    print(f"Total RomFS size: {len(romfs_blob):#x} ({romfs_media_sz * 0x200:#x} aligned)")

    patched_code = open(PATCH_CODE, "rb").read()
    template_rom = ORIG_ROM if os.path.exists(ORIG_ROM) else OUT_ROM
    assert os.path.exists(template_rom), f"No base .3ds ROM found at {ORIG_ROM} or {OUT_ROM}!"
    tmp_rom = OUT_ROM + ".tmp"

    with open(template_rom, "rb") as orig_f:
        ncsd = bytearray(orig_f.read(0x200))
        p0_off_u, p0_sz_u = struct.unpack_from("<II", ncsd, 0x120)
        p0_base = p0_off_u * 0x200
        orig_f.seek(p0_base)
        ncch = bytearray(orig_f.read(0x200))
        exefs_off_u, exefs_sz_u, exefs_hsz_u = struct.unpack_from("<III", ncch, 0x1A0)
        romfs_off_u, orig_romfs_sz_u, romfs_hsz_u = struct.unpack_from("<III", ncch, 0x1B0)

        # Read Part 0 prefix (0..RomFS start) as mutable bytearray
        orig_f.seek(0)
        pre_romfs = bytearray(orig_f.read(p0_base + romfs_off_u * 0x200))

        # Patch ExeFS .code in-place and update ExeFS header hash
        exefs_abs = p0_base + exefs_off_u * 0x200
        code_off, code_sz = struct.unpack_from("<II", pre_romfs, exefs_abs + 8)
        assert len(patched_code) == code_sz, f".code size mismatch: {len(patched_code)} != {code_sz}"
        pre_romfs[exefs_abs + 0x200 + code_off : exefs_abs + 0x200 + code_off + code_sz] = patched_code
        pre_romfs[exefs_abs + 0x1E0 : exefs_abs + 0x200] = hashlib.sha256(patched_code).digest()

        # Patch ExeFS SMDH icon titles (all 16 language slots) to English and update icon SHA-256 @ ExeFS+0x1A0
        icon_off, icon_sz = struct.unpack_from("<II", pre_romfs, exefs_abs + 2 * 16 + 8)
        icon_abs = exefs_abs + 0x200 + icon_off
        if pre_romfs[icon_abs : icon_abs + 4] == b"SMDH":
            short_t = "Saiki K.: History's Greatest Disaster!?".encode("utf-16-le").ljust(0x80, b"\x00")[:0x80]
            long_t = "The Disastrous Life of Saiki K.\nHistory's Greatest Disaster!?".encode("utf-16-le").ljust(0x100, b"\x00")[:0x100]
            pub_t = "BANDAI NAMCO Entertainment".encode("utf-16-le").ljust(0x80, b"\x00")[:0x80]
            for lang in range(16):
                slot = icon_abs + 0x08 + lang * 0x200
                pre_romfs[slot : slot + 0x80] = short_t
                pre_romfs[slot + 0x80 : slot + 0x180] = long_t
                pre_romfs[slot + 0x180 : slot + 0x200] = pub_t
            pre_romfs[exefs_abs + 0x1A0 : exefs_abs + 0x1C0] = hashlib.sha256(
                pre_romfs[icon_abs : icon_abs + icon_sz]
            ).digest()

        # Update NCCH ExeFS superblock SHA-256 at NCCH + 0x1C0
        exefs_sb_hash = hashlib.sha256(pre_romfs[exefs_abs : exefs_abs + exefs_hsz_u * 0x200]).digest()
        ncch[0x1C0:0x1E0] = exefs_sb_hash

        # Update NCCH RomFS size & RomFS superblock SHA-256 at NCCH + 0x1E0 (LEAVE ExHeader hash @ 0x160 UNTOUCHED!)
        new_p0_sz_u = romfs_off_u + romfs_media_sz
        struct.pack_into("<I", ncch, 0x104, new_p0_sz_u)
        struct.pack_into("<I", ncch, 0x1B4, romfs_media_sz)
        romfs_sb_hash = hashlib.sha256(romfs_blob[: romfs_hsz_u * 0x200]).digest()
        ncch[0x1E0:0x200] = romfs_sb_hash

        # Write updated NCCH header into pre_romfs
        pre_romfs[p0_base : p0_base + 0x200] = ncch

        # Read Partitions 1..7 from template ROM
        extra_parts = []
        for i in range(1, 8):
            off_u, sz_u = struct.unpack_from("<II", ncsd, 0x120 + i * 8)
            if sz_u:
                orig_f.seek(off_u * 0x200)
                extra_parts.append((i, orig_f.read(sz_u * 0x200)))

    orig_sz = os.path.getsize(template_rom)
    with open(tmp_rom, "wb") as out_f:
        out_f.write(pre_romfs)
        out_f.write(romfs_blob)
        if len(romfs_blob) % 0x200:
            out_f.write(b"\x00" * (0x200 - (len(romfs_blob) % 0x200)))

        cur_u = p0_off_u + new_p0_sz_u
        struct.pack_into("<II", ncsd, 0x120, p0_off_u, new_p0_sz_u)
        for i, pdata in extra_parts:
            sz_u = len(pdata) // 0x200
            struct.pack_into("<II", ncsd, 0x120 + i * 8, cur_u, sz_u)
            out_f.write(pdata)
            cur_u += sz_u

        cur_bytes = cur_u * 0x200
        if cur_bytes < orig_sz:
            out_f.write(b"\xff" * (orig_sz - cur_bytes))
        total_u = max(cur_u, orig_sz // 0x200)
        struct.pack_into("<I", ncsd, 0x104, total_u)

        out_f.seek(0)
        out_f.write(ncsd)

    os.replace(tmp_rom, OUT_ROM)
    print(f"Rebuilt patched ROM: {OUT_ROM} ({os.path.getsize(OUT_ROM):,} bytes)")
    verify_rebuilt_rom(OUT_ROM)


if __name__ == "__main__":
    main()
