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
    ("セーブデータが破損しています。\nフォーマットを行います。", "Save data corrupt.\nFormat.."),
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
    ("セーブデータがこわれています。\nフォーマットを行います。", "Save corrupt.\nFormatting.."),
    ("セーブデータを作成しています。", "Creating save.."),
    ("ゲームデータをセーブ中。", "Saving..."),
    ("空き容量が不足しています\n正常にセーブできませんでした。\n", "Not enough space.\nSave fail\n"),
    ("正常にセーブされました。", "Saved!"),
    ("セーブデータを作成しました。", "Save created!"),
    ("【Ψ新ファッション】の【ふくそう】で\n【楠雄サンタ服】が使用可能になりました。", "Fashion/Outfits:\nKusuo Santa unlocked!"),
    ("【Ψ新ファッション】の【ふくそう】で\n【楠子メイド服】が使用可能になりました。", "Fashion/Outfits:\nKuriko Maid unlocked!"),
    ("【Ψ新ファッション】の【ふくそう】で\n【楠子制服夏】が使用可能になりました。", "Fashion/Outfits:\nKuriko Summer unlock!"),
    ("【Ψ新ファッション】の【ふくそう】で\n【楠雄制服夏】が使用可能になりました。", "Fashion/Outfits:\nKusuo Summer unlock!"),
    ("【Ψ新ファッション】の【ふくそう】で\n【楠子体操着】が使用可能になりました。", "Fashion/Outfits:\nKuriko Gym unlocked!"),
    ("【Ψ新ファッション】の【ふくそう】で\n【楠子制服冬】が使用可能になりました。", "Fashion/Outfits:\nKuriko Winter unlock!"),
    ("【Ψ新ファッション】の【ふくそう】で\n【楠雄制服冬】が使用可能になりました。", "Fashion/Outfits:\nKusuo Winter unlock!"),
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
    ("セーブデータはフォーマットされていません。\nフォーマットを行います。", "Save unformatted.\nFormatting now.."),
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
    # Patch both to always align to the left inner edge of whichever bubble is shown: X = bubble_X - 41.
    # (Bubble interior is bubble_X - 44 .. bubble_X + 44 = 88px wide; -41 gives 3px left margin, 78px wrap leaves 7px right margin.)
    dyn_x_patches = [
        (0x0AD500, 0xE0801100, 0xE2451029, "0x1ad500: sub r1, r5, #41 (X = bubble_X - 41)"),
        (0x0AD504, 0xE3500003, 0xEA000005, "0x1ad504: b 0x1ad520 (skip vertical column math)"),
        (0x17A544, 0xE1A01000, 0xE2460029, "0x27a544: sub r0, r6, #41 (X = bubble_X - 41)"),
        (0x17A548, 0xE3510003, 0xEA000006, "0x27a548: b 0x27a568 (skip vertical column math)"),
    ]
    for off, expect, repl, desc in dyn_x_patches:
        cur = struct.unpack_from("<I", code, off)[0]
        assert cur == expect, f"Unexpected insn at 0x{off:x}: 0x{cur:08x} != 0x{expect:08x}"
        struct.pack_into("<I", code, off, repl)
        print(f"Patched 0x{0x100000+off:06x}: {desc}")

    # 1c. Also align initial talk speech bubble text X origins in setup_bubble (0x1ae3dc) to bubble_X - 41
    x_patches = [
        (0x0AE400, 0x03E0205F, 0x03E020B8, "r1==1 left bubble (-144): -96 -> -185"),
        (0x0AE410, 0x03A0207C, 0x03A02047, "r1==2 right-mid bubble (+112): +124 -> +71"),
        (0x0AE420, 0x03E0205F, 0x03E0209E, "r1==3 left-mid bubble (-118): -96 -> -159"),
        (0x0AE430, 0xE3A0208C, 0xE3A02067, "r1==0 right bubble (+144): +140 -> +103"),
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
