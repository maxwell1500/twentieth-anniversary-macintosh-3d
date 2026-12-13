# Twentieth Anniversary Macintosh (1997) — 1:1 3D-Printable Replica

> [!IMPORTANT]
> **Replica Project Only — Not Replacement Parts for Original TAM Hardware**
>
> This repository is a **from-scratch 1:1 visual replica and modern-hardware enclosure project** modeled from published exterior dimensions and reference photography. Because Apple never released official CAD files or internal chassis drawings for the Twentieth Anniversary Macintosh, **these parts will NOT fit, clip onto, or serve as drop-in replacements for an original 1997 TAM, its Bose base unit, or its ADB keyboard.** If you are restoring a genuine vintage TAM, please do not print parts from this repo expecting OEM mechanical compatibility.

A dimensionally faithful **1:1 scale** 3D model and **Bambu Lab P2S (`256 × 256 × 256 mm`, 0.4 mm nozzle)** printable `.3mf` / `.stl` enclosure kit for the **Apple Twentieth Anniversary Macintosh (TAM / "Spartacus", 1997)**—built procedurally in Python for Blender 4.3.

The goal of this project is to build a full-size, authentic-looking Apple TAM sleeper/replica desk setup using modern off-the-shelf components (a 12.1" LCD or tablet, a Raspberry Pi / N100 mini PC / Mac mini, a Logitech MX Mechanical Mini keyboard, a compact USB touchpad, and an optional DIY mini subwoofer).

| Main TAM Unit | ADB Keyboard + Trackpad | Bose Acoustimass Subwoofer |
|---|---|---|
| ![Main Front](main_front.png) | ![Keyboard Top](kb_top.png) | ![Subwoofer 3/4](sub_34.png) |

---

## Ready-to-Slice Bambu Studio `.3mf` Kits

All parts are verified **watertight** and pre-split/oriented to fit `<= 256 × 256 × 256 mm` on a Bambu Lab P2S build plate. When opening in Bambu Studio, choose **Import geometry only** to preserve your printer and filament presets.

### 1. Main TAM Unit + Horseshoe Stand — [`TAM_Main_Unit_P2S.3mf`](TAM_Main_Unit_P2S.3mf) (`stl/main/` — 21 parts)
- **1:1 Exterior Dimensions:** `419 W × 438 H × 260 D mm` (standing on horseshoe stand), `246 × 184 mm` (12.1" 4:3) screen bezel opening.
- **Hollowed 4-Quadrant Curved Shell (`01a`–`01d`):**
  - Large open universal electronics cavity (`~226 W × 285 H × 55 mm D`) behind the screen—fits a **Raspberry Pi 5**, **Intel N100 mini PC**, or **Mac mini M4** plus an LCD driver board.
  - Open `252 × 190 mm` front screen bay behind the removable bezel.
  - Open `216 × 248 mm` rear access window + `180 × 28 mm` open rear-bottom I/O cable pass-through channel.
  - Internal wire channels connecting the center cavity to two `55 mm` speaker pockets and a `50 mm` rear fan exhaust.
- **Removable 2-Piece Scooped Screen Bezel (`02a`–`02b`) + Top Trim (`02c`–`02d`):** Detaches cleanly so you can install or swap a 12.1" display or tablet later.
- **Separate 4-Piece Snap-In Speaker Grilles (`03a`–`03d`):** Designed to work either as **3D-printed acoustic mesh grilles** (print with `0` top/bottom shell layers and `35%` honeycomb infill in Bambu Studio) **or** as rigid frames to wrap real speaker grille cloth around before snapping into the front wings.
- **3-Piece Lower Front Face (`04a`–`04c`):** Split strictly along the real TAM vertical parting seams (Left controls, crowned CD-ROM door + header, Right controls) so there are no artificial seams on the lower front.
- **2-Piece Removable Rear Cover (`05a`–`05b`) & 3-Piece Flat-Printing Horseshoe Stand (`06a`–`06c`):** The horseshoe stand prints flat on the bed for maximum layer-line strength and plugs into the bottom corners of the reclined shell.

### 2. Keyboard Shell (MX Mechanical Mini + Trackpad) — [`TAM_Keyboard_MX_Mech_Mini_P2S.3mf`](TAM_Keyboard_MX_Mech_Mini_P2S.3mf) (`stl/keyboard/` — 9 parts)
- **Drop-In Cradle (`01`–`02`):** Sized for a **Logitech MX Mechanical Mini** (`312.6 × 131.55 mm`), split into interlocking left/right halves with alignment dowels, rear USB-C/power switch access slot, and an underside cable tunnel for the trackpad USB cord.
- **3-Piece Palm Rest & Trackpad Dock (`03`–`06`):** Two pillowed leather-style palm-rest wings flanking a removable center cradle sized for an intact plug-and-play **Perixx PERIPAD-501 II** (`86 × 75 × 11 mm` USB touchpad), plus an optional all-leather-style blank filler pad (`06_Trackpad_Blank_Filler.stl`).
- **AMS Test Keycap (`08a` + `08b`):** Includes a `1u` sculpted low-profile TAM keycap with a Kailh Choc V2 / MX `+` cross stem and flush 2-color italic `A` legend inlay so you can run a 5-minute fit test on your AMS before printing a full keycap set.

### 3. Functional Bose Acoustimass Subwoofer — [`TAM_Bose_Subwoofer_P2S.3mf`](TAM_Bose_Subwoofer_P2S.3mf) (`stl/subwoofer/` — 9 parts)
- **Seamless 1-Piece Acoustic Shell:** Scaled to `98.0%` (`206.8 W × 292.0 D × 264.6 H mm`) so every outer ring prints diagonally on a `256 × 256 mm` bed as a **single airtight piece** with `7 mm` rigid walls (`~6.3 L` net sealed upper chamber) and zero vertical seams.
- **Interchangeable Internal Baffles (`05a` / `05b`):**
  - `05a_Baffle_5_25in.stl` — `122 mm` cutout, `138 mm` BCD (e.g., **Tang Band W5-1138SMF** or Dayton Audio 5.25" mini-sub).
  - `05b_Baffle_4in.stl` — `95 mm` cutout, `110 mm` BCD (e.g., **Dayton Audio TCP115-4** or Tang Band 4" mini-sub).
- **Interchangeable Rear Plates (`06a` / `06b`):** Choose between dual passive binding-post terminals or an active mini sub-amp plate (DC barrel jack + 3.5 mm/RCA input + volume knob for a compact TPA3116D2 sub amp).

### 4. Zero-Bezel iPad 9th Gen Holder (`82.6%` Scale) — Multi-Color ([`TAM_iPad_9thGen_MultiColor_P2S.3mf`](TAM_iPad_9thGen_MultiColor_P2S.3mf), 15 parts) & Simple ([`TAM_iPad_9thGen_P2S.3mf`](TAM_iPad_9thGen_P2S.3mf), 9 parts)
- **Zero visible tablet bezel:** Calibrated specifically for an **iPad 9th Gen (10.2" 4:3)** in landscape (`250.6 × 174.1 × 7.5 mm` body, `207.3 × 155.5 mm` lit area). The `203.2 × 152.0 mm` scooped bezel opening overlaps the lit display by `~2 mm` per side so **none of the iPad's bezel shows** (`346 W × 362 H mm` standing).
- **Color-separated Multi-Color kit (`stl/ipad_9thgen_multicolor/` — 15 parts, recommended):** Print each TAM material in its own matching filament and glue/screw together — **Champagne** 4-quadrant shell & 2-piece rear cover, **1-piece seamless Gunmetal** scooped screen bezel (`228.7 × 173.7 mm`, zero center seam!), **4 Cool Slate Gray** full-height speaker grilles (with 39 acoustic port holes per side), **Matte Charcoal** 9-button drop-in plate, **Metallic Silver** 2-piece horseshoe stand, and **Apple logo**. (A simpler 9-part single-body version is also kept in `stl/ipad_9thgen/`.)
- **Acoustically tuned dual-wing waveguides & real front speaker ports:** Routes BOTH iPad 9th Gen speakers forward out **39 front acoustic port holes per TAM speaker wing** (`~593 mm²` open mouth area per side) — the upper speaker feeds a direct expanding acoustic horn into the right wing (`~35 cm³` plenum), while the lower speaker feeds a large-bore flared crossover waveguide (`~240–275 mm²`) beneath the screen into the matching left wing plenum. All internal ceilings use 45° peaked roofs for 100% support-free printing.
- **Zero-foam mechanical acoustic seal:** Tightened `7.75 mm` pocket clamp, contour-matched interlocking tongue-and-groove labyrinth glue collars around both vertical duct seams at `Z = 151.6 mm`, a left-side self-centering bias wedge that seats the iPad flush against the right speaker intakes, and molded right-side acoustic back-dam ribs on the 2-piece rear cover (`4× M3` screws) — plus an isolated right-side 90° Lightning cable chase.

### 5. 1-Piece Zero-Bezel iPad mini 2 Holder (`63.0%` Scale) — [`TAM_iPad_Mini2_OnePiece_P2S.3mf`](TAM_iPad_Mini2_OnePiece_P2S.3mf) (`stl/ipad_mini2/` — 4 parts)
- **Prints in ONE seamless piece on a Bambu P2S:** At `63.0%` scale (`264 W × 254.5 H mm` body), the **entire TAM body** prints diagonally (`26°`) as a single seamless piece (`245.7 × 132.9 × 254.5 mm`), and the **entire horseshoe stand** (`255.5 × 166.0 mm`) prints flat in one piece!
- **Zero visible tablet bezel:** Calibrated for an **iPad mini 2 (7.9" 4:3)** (`200.0 × 134.7 × 7.5 mm` body, `160.2 × 120.1 mm` lit area) behind a `155.0 × 115.9 mm` scooped opening, with a rear-loading pocket, internal 90° Lightning cable channel, and 1-piece curved rear retaining cover (`4× M3` screws).

---

## Exploded Assembly Views

| Main Unit (21 parts) | Keyboard (MX Mechanical Mini) | Functional Subwoofer (9 parts) |
|---|---|---|
| ![Main Exploded](main_print_exploded.png) | ![KB Exploded](kb_print_exploded.png) | ![Sub Exploded](sub_print_exploded.png) |

| iPad 9th Gen Multi-Color Front | iPad 9th Gen Multi-Color Exploded | Tuned Dual-Wing Acoustic Waveguides |
|---|---|---|
| ![iPad 9th Gen Multi-Color Front](ipad_9thgen_multicolor_front.png) | ![iPad 9th Gen Multi-Color Exploded](ipad_9thgen_multicolor_exploded.png) | ![iPad 9th Gen Acoustics](ipad_9thgen_acoustics.png) |

| iPad 9th Gen Rear Loading | iPad mini 2 1-Piece Holder (`63.0%`) |
|---|---|
| ![iPad 9th Gen Rear](ipad_9thgen_rear_exploded.png) | ![iPad mini 2 Rear](ipad_mini2_rear_exploded.png) |

---

## Recommended Print Settings & Hardware (Bambu P2S, 0.4 mm Nozzle)

- **Main TAM Unit & Horseshoe Stand:**
  - `0.20 mm` layer height, `3–4` wall loops, `15–20%` gyroid infill (use `4–5` wall loops and `30%+` infill on the **Horseshoe Stand** parts for rigidity).
  - **Speaker grilles (`03a`–`03d`):** Either print solid with fuzzy skin, print with `0` top/bottom layers + `35%` honeycomb infill for plastic acoustic mesh, or wrap thin gray speaker cloth around the frames.
- **Keyboard Shell & AMS Test Keycap:**
  - Shell & palm rests: `0.20 mm` layer height, `3` wall loops, `15%` gyroid infill.
  - Test keycap (`08a` + `08b`): `0.12–0.16 mm` layer height with **Arachne** wall generator for crisp legend edges and accurate `+` stem fit.
  - Fasteners: `4× M3×5` heat-set inserts + `4× M3×10` screws to lock the palm wings to the front of the tray.
- **Functional Subwoofer:**
  - `0.20 mm` layer height, **`4–5` wall loops**, **`25–30%` gyroid infill** (PLA+ or PETG) to prevent cabinet resonance/buzzing.
  - Fasteners & sealing: `20× M4×6` brass heat-set inserts + `20× M4×12–16` screws (base, baffle, collar), `4× M3×5` inserts + `4× M3×8` screws (rear plate), thin `1–2 mm` foam gasket tape on the baffle/collar flanges, and polyfill stuffing inside the upper chamber.

---

## Repository Contents

### Master 1:1 Visual Models (Reference Geometry)
- `tam_main.py` / `tam_main.blend` — 1:1 Main TAM unit + horseshoe stand (`419 × 438 × 260 mm`)
- `tam_keyboard.py` / `tam_keyboard.blend` — 1:1 TAM ADB keyboard (`293 × 207 × 25 mm`, 76 sculpted keys, dual-line italic legends, custom 3D Apple/⌘/arrow glyphs)
- `tam_subwoofer.py` / `tam_subwoofer.blend` — 1:1 Bose Acoustimass base unit (`211 × 298 × 270 mm`)

### Functional Printable Kits (Bambu P2S)
- `tam_main_printable.py` / `tam_main_printable.blend` / `TAM_Main_Unit_P2S.3mf` / `stl/main/`
- `tam_keyboard_printable.py` / `tam_keyboard_printable.blend` / `TAM_Keyboard_MX_Mech_Mini_P2S.3mf` / `stl/keyboard/`
- `tam_subwoofer_printable.py` / `tam_subwoofer_printable.blend` / `export_subwoofer_3mf.py` / `TAM_Bose_Subwoofer_P2S.3mf` / `stl/subwoofer/`
- `tam_ipad_9thgen_multipart.py` / `tam_ipad_9thgen_multicolor.blend` / `TAM_iPad_9thGen_MultiColor_P2S.3mf` / `stl/ipad_9thgen_multicolor/`
- `tam_ipad_9thgen.py` / `tam_ipad_9thgen.blend` / `TAM_iPad_9thGen_P2S.3mf` / `stl/ipad_9thgen/`
- `tam_ipad_mini2.py` / `tam_ipad_mini2.blend` / `TAM_iPad_Mini2_OnePiece_P2S.3mf` / `stl/ipad_mini2/`

---

## Regenerating from Source (Blender 4.3+)

Every `.blend`, `.stl`, and `.3mf` file in this repository is generated parametrically from its Python script, making it easy to adjust tolerances, screen cutouts, or hardware pockets:

```bash
# Master 1:1 visual models + renders
blender --background --python tam_main.py
blender --background --python tam_keyboard.py
blender --background --python tam_subwoofer.py

# Functional Bambu P2S printable kits + STLs + .3mf
blender --background --python tam_main_printable.py
blender --background --python tam_keyboard_printable.py
blender --background --python tam_subwoofer_printable.py
```

---

## Status & Disclaimer

- **Work in Progress:** All meshes have been verified in Blender for 1:1 proportions, Bambu P2S bed fit, and manifold integrity, and test prints / tolerance tuning are ongoing.
- **Disclaimer:** This is an independent, non-commercial fan replica project. It is not affiliated with or endorsed by Apple Inc., Bose Corporation, Logitech, or Perixx, and is not intended to produce replacement parts for vintage Apple hardware.
