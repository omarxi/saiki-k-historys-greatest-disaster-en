#!/usr/bin/env python3
"""Patch ExeFS .code: switch dialogue speech bubbles to native horizontal mode + translate all UTF-16LE UI popups."""

import os
import struct

BASE_DIR = "/home/omar/.gemini/antigravity/scratch/saiki-k-tl"
ORIG_CODE = os.path.join(BASE_DIR, "extracted", "exefs", ".code")
OUT_CODE = os.path.join(BASE_DIR, "patched", "exefs_code.bin")

# Exact UTF-16LE Japanese string -> concise English replacement (strictly <= len(jp) chars!)
CODE_STRINGS = [
    ("【Ψ新ファッション】の【せいぎょそうち】で\n【", "[Fashion]/[Device]:\n["),
    ("】が使用可能になりました。", "] unlocked!"),
    ("【サウンドΨ生】で【", "[Sound]: ["),
    ("】\nが再生可能になりました。", "]\nunlocked!"),
    ("へんこうした内容をけっていしますか？", "Apply changes?"),
    ("へんこうした内容をキャンセルしますか？", "Cancel changes?"),
    ("空き容量がありません。セーブに失敗しました。", "No space. Save failed."),
    ("セーブデータを初期化してセーブしました。", "Reset & saved data."),
    ("このＱＲコードはすでに使用されています。", "QR Code used before."),
    ("このＱＲコードの特典は\nすでに解放されています。", "QR reward already\nopen."),
    ("このＱＲコードは、このゲームの\nＱＲコードではありません。", "Not a QR Code for\nthis game."),
    ("接続に失敗しました", "Conn err."),
    ("メディアへのアクセスにしっぱいしました", "Media read failed."),
    ("満室で入れませんでした", "Room full."),
    ("エラーが発生しました", "Error!"),
    ("通信が切断されました", "Disconn."),
    ("受信したデータが壊れています", "Bad recv data."),
    ("送信バッファに空きがありません", "Send buf full."),
    ("親機に接続を拒否されました", "Host refused."),
    ("親機が見つかりませんでした。", "No host found."),
    ("通信が中断されました。", "Comm lost."),
    ("セーブデータが破損しています。\nフォーマットを行います。", "Save corrupt.\nFormatting..."),
    ("無効なパラメータ", "Bad arg"),
    ("ＳＤカードが挿されていません。\nスナップ機能を無効にします。", "No SD Card.\nSnap disabled."),
    ("ＳＤカードが認識できません。\nスナップ機能を無効にします。", "SD Card err.\nSnap disabled."),
    ("タイトルに戻る前にセーブしますか？", "Save first?"),
    ("タイトル画面に戻ります。", "To Title."),
    ("正常にセーブしました。\nタイトル画面に戻ります。", "Saved!\nGoing to Title."),
    ("正常にフォーマットされました。", "Format done."),
    ("フォーマットに失敗しました。", "Format failed."),
    ("ゲームデータをロードしますか？", "Load game data?"),
    ("セーブデータをつくりなおしますか？", "New save data?"),
    ("ゲームデータをセーブしますか？", "Save game data?"),
    ("ゲームデータはセーブされていません。", "No save data."),
    ("正常にロードされました。", "Load done!"),
    ("ゲームデータをロードしました。", "Data loaded!"),
    ("セーブデータはこわれています。\nロードに失敗しました。", "Save corrupt.\nLoad failed."),
    ("セーブデータがこわれています。\nフォーマットを行います。", "Save corrupt.\nFormatting..."),
    ("セーブデータを作成しています。", "Making save..."),
    ("ゲームデータをセーブ中。", "Saving..."),
    ("空き容量が不足しています\n正常にセーブできませんでした。\n", "No free space.\nSave failed.\n"),
    ("正常にセーブされました。", "Saved!"),
    ("セーブデータを作成しました。", "Save created!"),
    ("【Ψ新ファッション】の【ふくそう】で\n【楠雄サンタ服】が使用可能になりました。", "Fashion/Outfits:\nKusuo Santa unlocked!"),
    ("【Ψ新ファッション】の【ふくそう】で\n【楠子メイド服】が使用可能になりました。", "Fashion/Outfits:\nKuriko Maid unlocked!"),
    ("【Ψ新ファッション】の【ふくそう】で\n【楠子制服夏】が使用可能になりました。", "Fashion/Outfits:\nKuriko Summer open!"),
    ("【Ψ新ファッション】の【ふくそう】で\n【楠雄制服夏】が使用可能になりました。", "Fashion/Outfits:\nKusuo Summer open!"),
    ("【Ψ新ファッション】の【ふくそう】で\n【楠子体操着】が使用可能になりました。", "Fashion/Outfits:\nKuriko Gym unlocked!"),
    ("【Ψ新ファッション】の【ふくそう】で\n【楠子制服冬】が使用可能になりました。", "Fashion/Outfits:\nKuriko Winter open!"),
    ("【Ψ新ファッション】の【ふくそう】で\n【楠雄制服冬】が使用可能になりました。", "Fashion/Outfits:\nKusuo Winter open!"),
    ("【Ψ新ファッション】の【ふくそう】で\n【楠雄カーデ】が使用可能になりました。", "Fashion/Outfits:\nKusuo Cardi unlocked!"),
    ("【Ψ新ファッション】の【ふくそう】で\n【楠雄はっぴ】が使用可能になりました。", "Fashion/Outfits:\nKusuo Happi unlocked!"),
    ("【Ψ新ファッション】の【せいぎょそうち】で\n【クマ(紫)】が使用可能になりました。", "Fashion/Device:\nBear (Purple) unlocked!"),
    ("【Ψ新ファッション】の【せいぎょそうち】で\n【イヌ(赤)】が使用可能になりました。", "Fashion/Device:\nDog (Red) unlocked!"),
    ("【Ψ新ファッション】の【せいぎょそうち】で\n【ネコ(黄)】が使用可能になりました。", "Fashion/Device:\nCat (Yellow) unlocked!"),
    ("【Ψ新ファッション】の【せいぎょそうち】で\n【ウサギ(先黒)】が使用可能になりました。", "Fashion/Device:\nBunny (Tip) unlocked!"),
    ("ストーリーを中断してメニューへ戻りますか？\n中断するとプレイ中の内容は失われます。", "Quit mission to menu?\nProgress is lost."),
    ("フォーマットしています。電源をOFFにしたり、\nカードを抜かないでください。", "Formatting... Do not turn\noff power."),
    ("ロードしています。電源をOFFにしたり、\nカードを抜かないでください。", "Loading... Do not turn\noff power."),
    ("セーブしています。電源をOFFにしたり、\nカードを抜かないでください。", "Saving... Do not turn\noff power."),
    ("セーブデータのアクセスに失敗しました。\n正常にロードできませんでした。", "Save access error.\nLoad failed."),
    ("セーブデータのアクセスに失敗しました。\n正常にセーブできませんでした。", "Save access error.\nSave failed."),
    ("楠雄が記憶消去を使い、セーブデータを\n消してしまいますがよろしいですか？", "Kusuo will wipe save data.\nContinue?"),
    ("復元能力は今日はもう使ってしまいました。\nセーブデータを本当に消しますか？", "Restoration used today.\nErase save?"),
    ("記憶消去でいままでプレイしてきたデータは\n二度と戻ってきません…それでも消しますか？", "Erased data cannot return.\nErase anyway?"),
    ("セーブデータはフォーマットされていません。\nフォーマットを行います。", "Save unformatted.\nFormatting..."),
    ("ＳＤカードが書き込み禁止になっています。\nスナップ機能を無効にします。", "SD Card locked.\nSnap disabled."),
    ("ＳＤカードの写真がいっぱいです。\nスナップの保存に失敗しました。\nスナップ機能を無効にします。", "SD photos full.\nSnap save failed.\nSnap off."),
    ("ＳＤカードの写真がいっぱいなので保存できません。\nスナップ保存に失敗しました。\nスナップ機能を無効にします。", "SD photos full, can't save.\nSnap failed.\nSnap off."),
    ("ＳＤカードのアクセスに失敗しました。\nスナップ機能を無効にします。", "SD access failed.\nSnap disabled."),
    ("ＳＤカードの空き容量が足りないので保存できません。\nスナップ機能を無効にします。", "SD Card full, can't save.\nSnap disabled."),
    ("通信が中断されました。\n※無線通信がOFFになっている場合\n\u3000無線通信をONにしてください。", "Comm lost.\nPlease turn wireless ON."),
    ("地下ダンジョン", "Dungeon"),
    ("エンディング", "Ending"),
    ("デモ 緊張", "Tense"),
    ("デモ 通常", "Norm"),
    ("デモ 楽しげ", "Fun"),
    ("タイトル", "Main"),
    ("ロンドン", "UK"),
    ("楠雄サンタ服", "Santa"),
    ("楠子メイド服", "Maid"),
    ("楠雄はっぴ", "Happi"),
    ("楠雄カーデ", "Cardi"),
    ("空助の陰謀・決戦！", "Kuusuke!"),
    ("空助の陰謀１", "Plot 1"),
    ("空助の陰謀２", "Plot 2"),
    ("楠雄の部屋", "Room"),
    ("ＰＫ学園", "PKHi"),
    ("緑地公園", "Park"),
    ("左脇腹町", "Town"),
    ("楠子制服夏", "KrSum"),
    ("楠雄制服夏", "KsSum"),
    ("楠子体操着", "KrGym"),
    ("楠子制服冬", "KrWin"),
    ("楠雄制服冬", "KsWin"),
    ("沖縄", "Ok"),
    ("森林", "Wd"),
]


def patch_code() -> bytes:
    code = bytearray(open(ORIG_CODE, "rb").read())

    # 1. Switch talk speech bubbles from vertical (1) to horizontal (0) at VA 0x1ae460 (file offset 0x0ae460)
    off_vert = 0x0AE460
    orig_insn = struct.unpack_from("<I", code, off_vert)[0]
    assert orig_insn == 0xE3A01001, f"Unexpected instruction at 0x{off_vert:x}: 0x{orig_insn:08x}"
    struct.pack_into("<I", code, off_vert, 0xE3A01000)  # MOV r1, #0
    print(f"Patched 0x{0x100000+off_vert:06x}: MOV r1, #1 -> MOV r1, #0 (native horizontal dialogue mode)")

    # 1b. Fix BOTH dynamic bubble X-centering overrides that ran right after setup_bubble (0x1ae3dc).
    # Originally they computed: X = bubble_X + num_lines * 10 - 21 (centering vertical right-to-left columns!),
    # which pushed multi-line horizontal English text off the right edge of the bubble!
    # Patch both to align to the inner left margin of whichever bubble is active ([r4, #0]):
    #   - r1 == 3 (narrow 84px bottom-left green Telepathy response bubble, X = -118, interior [-154.9, -81.8]):
    #       X = bubble_X - 33 = -151 (3.9px left margin, 66px wrap ends at -85, 2.2px+ right margin even at pin notch)
    #   - r1 == 0, 1, 2 (wider 96..112px bubbles):
    #       X = bubble_X - 41 (3px+ left margin, 78px wrap leaves 5..13px right margin)
    dyn_x_patches = [
        (0x0AD500, 0xE0801100, 0xE5940000, "0x1ad500: ldr r0, [r4, #0] (bubble slot 0..3)"),
        (0x0AD504, 0xE3500003, 0xE3500003, "0x1ad504: cmp r0, #3 (narrow bottom-left green bubble?)"),
        (0x0AD508, 0xE0851081, 0x02451021, "0x1ad508: subeq r1, r5, #33 (r1==3: X = -118 - 33 = -151)"),
        (0x0AD50C, 0xE2411015, 0x12451029, "0x1ad50c: subne r1, r5, #41 (other bubbles: X = bubble_X - 41)"),
        (0x0AD510, 0x02411001, 0xEA000002, "0x1ad510: b 0x1ad520 (skip vertical column math)"),
        (0x17A544, 0xE1A01000, 0xE5941000, "0x27a544: ldr r1, [r4, #0] (bubble slot 0..3)"),
        (0x17A548, 0xE3510003, 0xE3510003, "0x27a548: cmp r1, #3 (narrow bottom-left green bubble?)"),
        (0x17A54C, 0xE0800101, 0x02460021, "0x27a54c: subeq r0, r6, #33 (r1==3: X = -118 - 33 = -151)"),
        (0x17A550, 0xE0860080, 0x12460029, "0x27a550: subne r0, r6, #41 (other bubbles: X = bubble_X - 41)"),
        (0x17A554, 0xE2400015, 0xEA000003, "0x27a554: b 0x27a568 (skip vertical column math)"),
    ]
    for off, expect, repl, desc in dyn_x_patches:
        cur = struct.unpack_from("<I", code, off)[0]
        assert cur == expect, f"Unexpected insn at 0x{off:x}: 0x{cur:08x} != 0x{expect:08x}"
        struct.pack_into("<I", code, off, repl)
        print(f"Patched 0x{0x100000+off:06x}: {desc}")

    # 1c. Also align initial talk speech bubble text X origins in setup_bubble (0x1ae3dc)
    x_patches = [
        (0x0AE400, 0x03E0205F, 0x03E020B8, "r1==1 left bubble (-144, 100px wide): -96 -> -185"),
        (0x0AE410, 0x03A0207C, 0x03A02047, "r1==2 right-mid bubble (+112, 96px wide): +124 -> +71"),
        (0x0AE420, 0x03E0205F, 0x03E02096, "r1==3 bottom-left green bubble (-118, 84px wide): -96 -> -151"),
        (0x0AE430, 0xE3A0208C, 0xE3A02067, "r1==0 right bubble (+144, 100..112px wide): +140 -> +103"),
        (0x0AE43C, 0x03A02000, 0x03E02024, "r1==0 spk==100 center bubble (+4): 0 -> -37"),
    ]
    for off, expect, repl, desc in x_patches:
        cur = struct.unpack_from("<I", code, off)[0]
        assert cur == expect, f"Unexpected insn at 0x{off:x}: 0x{cur:08x} != 0x{expect:08x}"
        struct.pack_into("<I", code, off, repl)
        print(f"Patched 0x{0x100000+off:06x}: {desc}")

    # 1d. Tune font_talk layout pools (0x278C34 & 0x278D24):
    # CRITICAL: Keep scale = 1.0! When scale != 1.0, CFont::Draw (0x120624) takes a hardcoded-WHITE fallback path!
    # At scale = 1.0, it uses 0x126b08 (jet-black RGB=0.05 + alpha fade + 1:1 pixel-sharp NotoSans-Condensed 11px).
    # char_spacing = -1.0 cancels the engine's +1px advance so cursor_x += width exactly.
    # line_spacing = -9.0 gives 21 - 9 = 12px vertical line step; max_lines = 12.0 fits all 4,707 dialogues (max 10 lines).
    for pool_va in (0x278C34, 0x278D24):
        poff = pool_va - 0x100000
        vals = struct.unpack_from("<5f", code, poff)
        assert vals == (-2.0, 2.0, 4.0, 0.0, 1.0), f"Unexpected pool at 0x{pool_va:06x}: {vals}"
        struct.pack_into("<5f", code, poff, -1.0, -9.0, 12.0, 0.0, 1.0)
        print(f"Patched font_talk pool @ 0x{pool_va:06x}: char=-1.0, line=-9.0 (12px step), max_lines=12, scale=1.0 (black 1:1)")

    # 1e. Enable Telepathy scratch-off masks (0xF241..0xF361) & red highlights (0xF25A..0xF37A) in HORIZONTAL CFont::Draw (0x126b08)!
    # Originally, horizontal mode (0x126bc8) skipped [r4,#88] (ScratchMgr::AddRect), [r4,#90] (2-frame mask hide delay),
    # and [r4,#112] (red highlight color [r5,#772..780]). Since all text in the game is now horizontal, route 0x126b68
    # directly into the 0x126b6c loop, draw upright horizontal glyphs via 0x1f8164 (with [r4,#112] red check + [r5,#968]
    # alpha multiplier), and pass exact horizontal Bottom-Screen pixel coords to ScratchMgr::AddRect (0x1281bc):
    #   box.x = int(glyph_x + s17 + 160)   [passed as +220 because 0x1281d8 does sub r1, r1, #60]
    #   box.y = int(glyph_y + s16 + 124)   [exact top of NotoSans-Condensed 11px ink rows [4, 16)]
    #   box.w = int(glyph_w)               [exact horizontal glyph advance; zero gap, zero overlap]
    #   box.h = 12                         [covers 100% of ink rows [4, 16) with zero overlap onto adjacent lines]
    def _bl(from_va: int, to_va: int) -> int:
        return 0xEB000000 | (((to_va - (from_va + 8)) >> 2) & 0x00FFFFFF)

    def _b(from_va: int, to_va: int) -> int:
        return 0xEA000000 | (((to_va - (from_va + 8)) >> 2) & 0x00FFFFFF)

    assert struct.unpack_from("<I", code, 0x026B68)[0] == 0x0A000016, "Unexpected beq at 0x126b68"
    struct.pack_into("<I", code, 0x026B68, 0xE1A00000)  # nop (fall through into unified scratch+red+draw loop)

    draw_horiz_insns = [
        0xEE000A10,  # 0x126c58: vmov s0, r0              ([r4, #83] byte alpha)
        0xEDD50AF2,  # 0x126c5c: vldr s1, [r5, #968]      (CFont.alpha_mult)
        0xEDD42A03,  # 0x126c60: vldr s5, [r4, #12]       (glyph_x)
        0xED943A0C,  # 0x126c64: vldr s6, [r4, #48]       (tex_y int)
        0xED941A0B,  # 0x126c68: vldr s2, [r4, #44]       (tex_x int)
        0xE5941070,  # 0x126c6c: ldr  r1, [r4, #112]      (red highlight flag)
        0xE3510000,  # 0x126c70: cmp  r1, #0
        0x12851FC1,  # 0x126c74: addne r1, r5, #772       (red RGB @ [r5, #772..780])
        0x02851D09,  # 0x126c78: addeq r1, r5, #576       (normal RGB @ [r5, #576..584])
        0xEEF81A40,  # 0x126c7c: vcvt.f32.s32 s3, s0      (float(alpha_byte))
        0xED940A04,  # 0x126c80: vldr s0, [r4, #16]       (glyph_y)
        0xEEB83AC3,  # 0x126c84: vcvt.f32.s32 s6, s6      (float(tex_y))
        0xECD13A03,  # 0x126c88: vldmia r1, {s7..s9}      (RGB)
        0xE2841024,  # 0x126c8c: add  r1, r4, #36         (&[r4, #36])
        0xE5950004,  # 0x126c90: ldr  r0, [r5, #4]        (texture ptr)
        0xEE611A89,  # 0x126c94: vmul.f32 s3, s3, s18     (alpha / 255.0)
        0xEE205AA1,  # 0x126c98: vmul.f32 s10, s1, s3     (alpha_mult * alpha / 255.0)
        0xEE700A08,  # 0x126c9c: vadd.f32 s1, s0, s16     (glyph_y + origin_Y)
        0xEE320AA8,  # 0x126ca0: vadd.f32 s0, s5, s17     (glyph_x + origin_X)
        0xEEF82AC1,  # 0x126ca4: vcvt.f32.s32 s5, s2      (float(tex_x))
        0xEEB01A69,  # 0x126ca8: vmov.f32 s2, s19         (0.0 Z)
        0xECD11A02,  # 0x126cac: vldmia r1, {s3..s4}      (glyph_w, glyph_h)
        _bl(0x126CB0, 0x1F8164),  # 0x126cb0: bl 0x1f8164 (draw upright horizontal glyph)
        _b(0x126CB4, 0x126D74),   # 0x126cb4: b  0x126d74 (next glyph)
    ]
    assert struct.unpack_from("<I", code, 0x026C58)[0] == 0xEE000A10, "Unexpected insn at 0x126c58"
    for idx_i, insn in enumerate(draw_horiz_insns):
        struct.pack_into("<I", code, 0x026C58 + idx_i * 4, insn)

    scratch_patches = [
        (0x026D08, 0xED940A09, 0xE1A00000, "0x126d08: nop (skip vertical glyph_w load)"),
        (0x026D10, 0xEE300A0A, 0xEEBD0ACA, "0x126d10: vcvt.s32.f32 s0, s20 (box.h = int(12.0))"),
        (0x026D14, 0xEEBD0AC0, 0xE1A00000, "0x126d14: nop"),
        (0x026D24, 0xEDD42A0A, 0xEDD42A09, "0x126d24: vldr s5, [r4, #36] (box.w = glyph_w)"),
        (0x026D30, 0xEE333A22, 0xE1A00000, "0x126d30: nop (keep s6 = glyph_x)"),
        (0x026D44, 0xEE322A4A, 0xE1A00000, "0x126d44: nop (keep s4 = glyph_y + s16 + 124)"),
    ]
    for off, expect, repl, desc in scratch_patches:
        cur = struct.unpack_from("<I", code, off)[0]
        assert cur == expect, f"Unexpected insn at 0x{off:x}: 0x{cur:08x} != 0x{expect:08x}"
        struct.pack_into("<I", code, off, repl)

    assert struct.unpack_from("<4f", code, 0x026E30) == (120.0, 200.0, 1.0, 3.0), "Unexpected pool at 0x126e30"
    struct.pack_into("<4f", code, 0x026E30, 124.0, 220.0, 12.0, 0.0)
    print("Patched CFont::Draw (0x126b68..0x126e3c): enabled horizontal Telepathy scratch-off masks & red highlights!")

    # 1f. Expand small 32-glyph UI CFont buffer at 0x27d480 (quest_info / menu_qrd / esp_0001) to 128 glyphs
    # so longer English objective banners and Download Play / QR popups can NEVER overflow the heap buffer!
    assert struct.unpack_from("<I", code, 0x17D480)[0] == 0xE3A01020, "Unexpected insn at 0x27d480"
    struct.pack_into("<I", code, 0x17D480, 0xE3A01080)  # MOV r1, #32 -> MOV r1, #128
    print("Patched 0x27d480: CFont::Init(32) -> CFont::Init(128) (prevents UI banner/popup glyph buffer overflow)")

    # 2. Patch UTF-16LE system/UI popup strings in-place (longest first so suffixes don't clobber full strings)
    replaced_count = 0
    for jp, en in sorted(CODE_STRINGS, key=lambda x: len(x[0]), reverse=True):
        jp_b = jp.encode("utf-16-le") + b"\x00\x00"
        en_b = en.encode("utf-16-le") + b"\x00\x00"
        assert len(en_b) <= len(jp_b), f"EN too long for {jp!r}: {len(en_b)} > {len(jp_b)} ({en!r})"
        padded = en_b + b"\x00" * (len(jp_b) - len(en_b))
        pos = 0
        hits = 0
        while True:
            idx = code.find(jp_b, pos)
            if idx == -1:
                break
            code[idx : idx + len(jp_b)] = padded
            hits += 1
            pos = idx + len(jp_b)
        if hits == 0:
            print(f"  WARN: not found in .code: {jp!r}")
        replaced_count += hits

    print(f"Patched {replaced_count} UTF-16LE UI/system strings in .code")
    os.makedirs(os.path.dirname(OUT_CODE), exist_ok=True)
    with open(OUT_CODE, "wb") as f:
        f.write(code)
    return bytes(code)


if __name__ == "__main__":
    patch_code()
