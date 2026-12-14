# 🐝 BSS Value Inspector

A fast, lightweight desktop value checker for **Bee Swarm Simulator** with screen OCR, accurate 0–5★ potential detection, **Caustic Wax EV pricing**, live market overrides, a trade calculator, and automatic updates.

---

## ⬇ Download for Windows

[![Download BSS_Value_Inspector.exe](https://img.shields.io/badge/⬇_DOWNLOAD-BSS__Value__Inspector.exe-2ea44f?style=for-the-badge&logo=windows)](https://github.com/kmita6e-a11y/Bss_Value_Inspector/releases/latest/download/BSS_Value_Inspector.exe)
[![Download Website](https://img.shields.io/badge/🌐_WEBSITE-Open_Download_Page-38bdf8?style=for-the-badge)](https://kmita6e-a11y.github.io/Bss_Value_Inspector/)

👉 **[Direct Download: `BSS_Value_Inspector.exe`](https://github.com/kmita6e-a11y/Bss_Value_Inspector/releases/latest/download/BSS_Value_Inspector.exe)** *(always grabs the latest release)*

### Quick Install (3 Steps)
1. **Download one file:** `BSS_Value_Inspector.exe` using the button above *(you do not need any of the code files in this repo)*.
2. **Run it** from anywhere (e.g. Desktop).
   > If Windows SmartScreen says *"Windows protected your PC"*, click **More info → Run anyway** (standard warning for unsigned free community apps).
3. **Done!** No Python required — values, live market overrides, and app updates happen automatically.

---

### Key Features
* ✂️ **Screen & Discord Scan (`Alt+Q` / `Alt+X` / `Ctrl+V`)** — reads Roblox tooltips and Discord trade cards (even nameless cards via icon + stat matching).
* ⭐ **Accurate 0–5★ Potential Detection** — works cleanly on light Roblox tooltips, BSSTRADES cards, and dark Discord themes.
* 🟣 **Per-Slot Wax Detection & Caustic Gamble EV** — detects Caustic / Hard / Soft / Swirled waxes, gives interactive 5-slot editing, and computes realistic Swirled-reroll odds & Expected Value for **1/5 Caustic** beequips with open slots.
* 📈 **Live Market Overrides** — combines the full community Google Sheet with fast `prices_live.json` updates (synced every 20 minutes), dynamic Turpentine profitability, and trend indicators.
* 🤝 **Trade Calculator & Sticker Log** — WIN / FAIR / LOSE calculator, 1-click **Copy for Discord**, and live Roblox sticker log inspection (Creator, Trades, Duped / Locked flags).
* 🔄 **Auto-Updates (GitHub + Google Drive fallback)** — SHA-256 verified hot-updates, automatic `.exe` self-updates, and crash rollback protection.
* 🌐 **English & Russian UI** — English by default, switchable anytime in `⚙ Settings`.

---

<details>
<summary>🛠 Developer Notes: Releasing Updates</summary>

* **Live market price tweaks (no app restart needed):** Edit `prices_live.json` and push to `main`. Users receive updated prices within 20 minutes (or instantly on `↻`).
* **Fast code update (no `.exe` rebuild):** Edit `bss_value_inspector.pyw`, run `prepare_update.bat`, and push `bss_value_inspector.pyw` + `manifest.json`.
* **Launcher / `.exe` update:** Run `build_exe.bat` locally or trigger the `Build & Publish Release` GitHub Actions workflow (`v*` tag). Existing `.exe` copies self-update automatically.

</details>
