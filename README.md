# Twentieth Anniversary Macintosh (1997) — 1:1 3D-Printable Replica

A dimensionally faithful **1:1 scale** 3D model and **Bambu Lab P2S (`256 × 256 × 256 mm`, 0.4 mm nozzle)** printable enclosure kit for the **Apple Twentieth Anniversary Macintosh (TAM, 1997)**—built procedurally in Python for Blender 4.3.

Includes both **clean 1:1 visual master `.blend` files** and **separate functional, hollowed, ready-to-slice `.3mf` / `.stl` kits**:

| Main TAM Unit | ADB Keyboard + Trackpad | Bose Acoustimass Subwoofer |
|---|---|---|
| ![Main Front](main_front.png) | ![Keyboard Top](kb_top.png) | ![Subwoofer 3/4](sub_34.png) |

---

## Ready-to-Slice Bambu Studio `.3mf` Kits

All parts are verified **watertight** and sized `<= 256 × 256 × 256 mm` for a Bambu Lab P2S build plate:

1. **[`TAM_Main_Unit_P2S.3mf`](TAM_Main_Unit_P2S.3mf)** (`stl/main/` — 21 parts)
   - **1:1 Dimensions:** `419 W × 438 H × 260 D mm` (standing on horseshoe stand), `246 × 184 mm` (12.1" 4:3) screen opening.
   - **Hollowed 4-quadrant curved shell** with an open universal electronics cavity (`~226 × 285 × 55 mm`—fits a Raspberry Pi 5, N100 mini PC, or Mac mini M4), open 12.1" screen bay, open rear access window, open rear-bottom I/O cable bay, internal speaker wire channels to two `55 mm` speaker pockets, and a `50 mm` rear fan exhaust.
   - **Removable 2-piece scooped screen bezel**, **4 snap-in speaker grille panels** (printable mesh or real acoustic cloth wrap frames), **3-piece lower front face** split along the real TAM vertical seams, **2-piece removable rear cover**, and a **3-piece flat-printing horseshoe stand**.

2. **[`TAM_Keyboard_MX_Mech_Mini_P2S.3mf`](TAM_Keyboard_MX_Mech_Mini_P2S.3mf)** (`stl/keyboard/` — 9 parts)
   - **Drop-in TAM shell for Logitech MX Mechanical Mini** (`312.6 × 131.55 mm`), split into 2 interlocking halves with alignment dowels, rear USB-C/power switch access slot, and underside cable channel.
   - **3-piece palm rest** with an intact drop-in center cradle for the plug-and-play **Perixx PERIPAD-501 II** (`86 × 75 × 11 mm` USB touchpad) plus an optional all-leather-style blank filler pad.
   - **AMS 2-color `1u` test keycap** (`Kailh Choc V2 / MX +` stem) with bottom-left italic legend inlay so you can dial in stem fit in 5 minutes before printing a full keycap set.

3. **[`TAM_Bose_Subwoofer_P2S.3mf`](TAM_Bose_Subwoofer_P2S.3mf)** (`stl/subwoofer/` — 9 parts)
   - **Functional down-firing acoustic subwoofer enclosure** at `98%` scale (`206.8 W × 292.0 D × 264.6 H mm`) so every outer ring prints diagonally on a `256 × 256 mm` bed as a **seamless, airtight 1-piece shell** (`7 mm` rigid walls, `~6.3 L` upper chamber).
   - Includes **interchangeable internal speaker baffles** (`5.25"` for Tang Band W5-1138SMF / Dayton 5.25", and `4"` for Dayton TCP115-4) and **interchangeable rear plates** (passive binding posts or active mini sub amp cutout).

---

## Exploded Assembly Views

| Main Unit (21 parts) | Keyboard (MX Mechanical Mini) | Functional Subwoofer (9 parts) |
|---|---|---|
| ![Main Exploded](main_print_exploded.png) | ![KB Exploded](kb_print_exploded.png) | ![Sub Exploded](sub_print_exploded.png) |

---

## Repository Contents

### Master 1:1 Visual Models (Untouched Reference Geometry)
- `tam_main.py` / `tam_main.blend` — 1:1 Main TAM unit + continuous horseshoe stand (`419 × 438 × 260 mm`)
- `tam_keyboard.py` / `tam_keyboard.blend` — 1:1 TAM ADB keyboard (`293 × 207 × 25 mm`, 76 sculpted keys, dual-line italic legends, custom 3D Apple/⌘/arrow glyphs)
- `tam_subwoofer.py` / `tam_subwoofer.blend` — 1:1 Bose Acoustimass base unit (`211 × 298 × 270 mm`)

### Functional Printable Kits (Bambu P2S)
- `tam_main_printable.py` / `tam_main_printable.blend` / `TAM_Main_Unit_P2S.3mf` / `stl/main/`
- `tam_keyboard_printable.py` / `tam_keyboard_printable.blend` / `TAM_Keyboard_MX_Mech_Mini_P2S.3mf` / `stl/keyboard/`
- `tam_subwoofer_printable.py` / `tam_subwoofer_printable.blend` / `export_subwoofer_3mf.py` / `TAM_Bose_Subwoofer_P2S.3mf` / `stl/subwoofer/`

---

## Regenerating from Source (Blender 4.3+)

```bash
blender --background --python tam_main.py
blender --background --python tam_keyboard.py
blender --background --python tam_subwoofer.py

# Functional P2S printable kits + STLs + .3mf
blender --background --python tam_main_printable.py
blender --background --python tam_keyboard_printable.py
blender --background --python tam_subwoofer_printable.py
```

---

*Disclaimer: This is an independent, non-commercial fan/preservation replica project. Apple, Macintosh, Bose, Logitech, and Perixx are trademarks of their respective owners.*
