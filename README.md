# GTA VI Save Editor (Americas / LARP)

Desktop save editor for **Grand Theft Auto VI** story saves used with the PC recomp / Xbox-style save layout (**ASAV + JSAV**).

Built for profiles under LARP’s `7952987A` data folder. UI follows a pause-menu / Leonida look, with PT-BR, English, and Spanish.

## Demo

https://github.com/Aprovei/gta-vi-save-editor/releases/download/v1.0.0/demo.mp4

<video src="https://github.com/Aprovei/gta-vi-save-editor/releases/download/v1.0.0/demo.mp4" controls width="100%"></video>

[Download demo.mp4](https://github.com/Aprovei/gta-vi-save-editor/releases/download/v1.0.0/demo.mp4) · [All releases](https://github.com/Aprovei/gta-vi-save-editor/releases/latest)

---

## Tested with

| Runtime | Link |
| --- | --- |
| **LARP (LarpCity)** | [https://github.com/larpcity/larp](https://github.com/larpcity/larp) |

Validated against a local **LARP** install: open saves, edit cash / character / inventory, write back, and confirm the slot still appears in the in-game save list (sidecar hash must match).

This project is **not** affiliated with Rockstar Games, Take-Two, or the LARP maintainers.

---

## Download (Windows EXE)

1. Open **[Releases](https://github.com/Aprovei/gta-vi-save-editor/releases/latest)**
2. Download **`AmericasSaveEditor.exe`**
3. Optionally download **`demo.mp4`** for a walkthrough
4. Run the EXE (no Python install required)

Always **back up** your `Larp\data\7952987A\saves\...` folder before editing.

---

## Features

- Auto-discovers the LARP profile (`…\Larp\data\7952987A`)
- Lists story slots (`SARC####`), click to open
- Edit **cash**, health, clock, position, cheat flag
- Inventory: change quantities, add items from the bundled name tables
- Stats / attributes browser
- Duplicate or export a save copy
- Automatic `0.bak-*` backups + restore UI
- Auto-refresh of the save list (no manual rescan)
- Languages: **Portuguese (BR)**, **English**, **Spanish**

---

## How it works

### Save layout (LARP / Xbox container)

Each story slot lives in a folder like:

```text
Larp/data/7952987A/saves/<user>/<scid>/SARC0000~<hash>/vN/
  0          → ASAV (encrypted story save)
  1          → Save Game Header (296 bytes) — required for LARP to list the slot
  manifest   → name strings for the container
```

- **`0`**: ASAV header + AES-256-CTR payload + integrity tag. Payload decompresses (LZ4) to a **JSAV** blob that holds the JSON document (`CodeSaveBlocks` / `ScriptSaveBlocks`).
- **`1`**: must be rebuilt from `0` after every write. LARP treats a version as complete only when `1` is **byte-identical** to the header derived from `0` (Jenkins *joaat* over signed bytes of the whole ASAV, plus cascaded field hashes). If `1` is stale, the save **vanishes from the UI**.
- Money and items live in inventory bags inside the JSON (cash item + quantity / slot arrays).

### Editor pipeline

1. Decrypt & verify ASAV → JSAV → JSON body  
2. Parse JSON while **preserving duplicate keys** (ASAV quirk; a normal `json.loads` round-trip shrinks the body and can break listing)  
3. Apply edits in memory  
4. Serialize with LARP-friendly formatting (CRLF between top-level blocks, floats as `.6f`)  
5. Rebuild JSAV → compress → encrypt → update ASAV sizes / checksum / tag  
6. Regenerate sidecar `1` with the correct joaat hashes  
7. Keep a timestamped backup of the previous `0` / `1`

### Project layout (source)

| Path | Role |
| --- | --- |
| `editor.py` | CustomTkinter UI (pages, i18n, responsive sidebar) |
| `model.py` | Discover / read / edit / write saves, sidecar, backups, catalog |
| `codec.py` | ASAV decrypt / encrypt, LZ4, JSAV, integrity tag |
| `i18n.py` | PT-BR / EN / ES strings |
| `icons.py` | SVG-style icons & flags → `CTkImage` |
| `names/*.tsv` | Hash → label tables (items, slots, stats, …) |
| `assets/` | Icons and UI art |
| `build_exe.bat` | One-shot PyInstaller build |

---

## Run from source

**Requirements:** Python 3.10+ (tested on 3.14), Windows recommended.

```bash
git clone https://github.com/Aprovei/gta-vi-save-editor.git
cd gta-vi-save-editor
python -m pip install -r requirements.txt
python editor.py
```

Point the profile path at your LARP data folder if auto-discovery misses it, for example:

```text
C:\...\Larp\data\7952987A
```

---

## Build the EXE yourself

```bash
build_exe.bat
```

Output: `dist\AmericasSaveEditor.exe` (one-file, windowed).

---

## Safety notes

- Editing saves can corrupt a slot. The editor writes `0.bak-<timestamp>` next to the save; use **Backups** in the app or copy the folder manually.
- Close LARP (or leave the load screen) before overwriting files when possible.
- After a successful write, both **`0` and `1`** must stay in sync — the editor regenerates `1` automatically.

---

## License

[MIT](LICENSE) © 2026 Aprovei

Grand Theft Auto and related marks are trademarks of Take-Two Interactive / Rockstar Games. This tool is an unofficial fan project for educational and personal use with legally obtained game data.
