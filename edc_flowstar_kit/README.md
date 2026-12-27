# EDC Flowstar Jester kit: source

These are the generators for the pastel harlequin lace kit: the star top cups, the wrap-around belt with flowstars, the 6-panel hat lace and trim, and the 220 mm print plates.

The finished print files (STLs, 3MFs and plates) were exported from these scripts and live in Google Drive. To change anything, edit a script and rebuild.

## Setup
```
pip install shapely trimesh opencv-python-headless pillow matplotlib numpy mapbox-earcut manifold3d scipy ezdxf networkx lxml
cd source_scripts
```

## Which script builds what
| Script | Builds |
|---|---|
| `lace.py` | Star lace cups (146 mm) and the test swatch |
| `belt4.py` | Wrap-around belt: pennants + flowstars (uses `belt3.py` for the star and pennant shapes) |
| `hat3d.py` | 6 hat panel laces + cutting template (uses `hatlace.py`) |
| `hatlace.py` | Hat trim segments |
| `plates.py`, `plates2.py`, `export_plates.py` | Pack everything onto the Ender 3 V3 SE plates (220 mm) |

The other scripts are shared helpers.
- `trace.json` is the cup outline traced from the listing photo.
- `ref_images/` holds the reference photos the scripts read.

## Settings you can change
| Setting | What it changes |
|---|---|
| `R_OUT` | Cup size: center to point, 73 = 146 mm across |
| `BELT_CIRC` | Belt length around, in mm (860 = 34") |
| `HEAD` | Head size in mm (560) |
| `LACE_SCALE` | How big the lace pattern is |
| `STAR_R` | Flowstar size |

Set `PREVONLY=1` to render previews only, without exporting STLs.
