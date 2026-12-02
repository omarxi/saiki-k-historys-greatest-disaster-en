# The Disastrous Life of Saiki K.: History's Greatest Disaster?! — English Translation Patch (3DS)

Full English translation patch (`xdelta3`) for *Saiki Kusuo no Ψ-nan: Shijou Ψ-dai no Ψ-nan?!* (Nintendo 3DS, Title ID: `00040000001A0D00`).

## What's Translated
- **All 31 Story Quests (`4,707 / 4,707` lines):** Full English dialogue rendered in native horizontal left-to-right speech bubbles (`NotoSans-Condensed` 11px).
- **Menus, Settings & Status Screens:** Title Screen, Kusuo's Room Hub, Options/Settings, Power-Up Plan, Fashion/Outfits, Info, Sound Test, QR Code Scanner, and Save/Load/Format dialogs.
- **All 10 Tutorials & In-Game HUD:** 3DS Controls diagram, Mission 1–5 tutorial cards (`tutorial01`–`08`), Psychic Lab tips, mission objective banners, results, and Game Over / Mission Clear screens.
- **Minigames & Multiplayer:** Breathing, Precognition, all 19 X-Ray Lab cards, Psychic Lab menus/ratings, and Download Play lobby/popups.
- **ExeFS & HOME Menu:** All 103 UTF-16LE system/save/SD/unlock strings in `.code` and the 3DS HOME Menu icon/title (`SMDH`).

## How to Patch

You need a **decrypted** Japanese `.3ds` ROM of *Saiki Kusuo no Sainan: Shijou Saidai no Sainan?!* matching:
- **Base ROM SHA-256:** `ea8f14af704c60ca7fe0d9bd729292a70398662604651513590293fbe7c58097`

### Option A: Delta Patcher (Windows / macOS / Linux GUI)
1. Download [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher/releases) (or UniPatcher on Android).
2. Set **Original file** to your decrypted Japanese `.3ds` ROM.
3. Set **XDelta patch** to `patched/Saiki_K_EN.xdelta`.
4. Click **Apply patch**.

### Option B: `xdelta3` CLI
```bash
xdelta3 -d -s "Saiki_JP_Decrypted.3ds" patched/Saiki_K_EN.xdelta "Saiki_K_EN.3ds"
```

- **Expected Patched ROM SHA-256:** `47882bb391e00779f51098a7a33caf46465b1c006d48f2abaae28f24a7419dd6`

## Repository Contents
- `patched/Saiki_K_EN.xdelta` — Ready-to-apply `xdelta3` binary patch (`9.9 MB`).
- `quest_translations/` — Aligned and verified JSON translations for Quests `00`–`30`.
- `tools/` — Extraction, `LZS\0` compression, `.pac` repacking, `FONT` glyph rendering, `FTXT` text rebuilding, `CTPK` texture encoding, `.code` ARM32 patching, and `.3ds` NCSD/NCCH/IVFC rebuilding scripts.

## Credits
- **Quest Dialogue Translations:** Based on the GameFAQs English translation guides by **alulu** (Quests 00–16) and **hanett** (Quests 17–30 & Game Over).
