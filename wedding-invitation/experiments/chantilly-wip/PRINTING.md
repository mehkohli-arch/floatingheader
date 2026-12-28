# Printing the lace envelope (TPU 95A, Ender 3 V3 SE, 0.4 mm nozzle)

Files: `stl/lace_envelope.stl` (126 x 163 mm sheet, 1.0 mm thick) and
`stl/lace_test_piece.stl` (60 x 80 mm settings test). Print the test piece first.

Sliced in OrcaSlicer 2.5.4:

| File | Time | Filament | Layers |
|---|---|---|---|
| lace_envelope.stl | 2 h 36 min | 18.0 g | 21 |
| lace_test_piece.stl | 31 min | 3.3 g | |

## OrcaSlicer profile

- **Printer:** Creality Ender-3 V3 SE, 0.4 nozzle.
- **Filament:** Generic TPU. Dry it at 50–55 °C for 6 h.
- **Temperatures:** nozzle 220 °C (first layer 225 °C), bed 45 °C. Max volumetric speed 5 mm³/s.
- **Layers:** 0.2 mm, first layer 0.2 mm.
- **Walls and infill:** Arachne, 2 walls, 100 % infill. Ironing off, supports off.
- **Elephant foot compensation: 0.** More thins the 0.45 mm lace threads until they vanish.
- **Skirt loops 0, no brim.** The sheet nearly fills the bed, and the start purge line primes the nozzle.
- **Speeds (mm/s):**

  | Feature | Speed |
  |---|---|
  | Outer wall | 30 |
  | Inner wall | 40 |
  | Solid infill | 40 |
  | Top surface | 30 |
  | Gap fill | 30 |
  | Small perimeters | 20 |
  | First layer | 20 |
  | First-layer infill | 25 |
  | Travel | 200 |

- **Accelerations (mm/s²):** default 1500, outer wall 1000, first layer 500, travel 2500.
- **Retraction:** 0.8 mm at 30 mm/s, no Z-hop. Avoid crossing walls on.
- **Cooling:** part fan 60 % minimum, 80 % maximum, off for the first layer. Slow down when a layer takes under 10 s, with a minimum speed of 10 mm/s.
- **Orientation:** lettering side face down on the bed.
- **Removal:** let the bed cool, then peel slowly from a corner. Use a glue stick on smooth PEI or glass.
