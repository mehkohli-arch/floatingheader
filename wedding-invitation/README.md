# Lace envelope-fold invitation: Meher & Marlon, Valley of Fire, May 20, 2027

One 3D-printed lace sheet that **folds into its own envelope** and **opens into a full-page invitation**.

- **Folded:** about 6½ × 3 in (165 × 78 mm), closed with a lace medallion that snaps shut.
- **Opened:** a 6½ × 8½ in page (166 × 215 mm, sized to fit a 220 × 220 mm bed) with a Chantilly-style lace border on every outer edge. It has three panels:
  - **Top flap:** the pointed flap, with the lace running up both sides to a round tip where the seal sits.
  - **Middle panel:** six short lines of small, evenly spaced gold capitals with one script "&" and a gold hairline, surrounded by plenty of white space.
  - **Bottom panel:** four corner slits hold a **paper details card about 4¾ × 1⅞ in (120 × 48 mm)**.

| Closed | Opened | Medallion snap | Lace close-up |
|---|---|---|---|
| ![](renders/closed.png) | ![](renders/open.png) | ![](renders/medallion_closeup.png) | ![](renders/lace_detail.png) |

## The lace medallion snap
The flap tip is a round openwork lace medallion, a little doily. Its raised center button carries the M & M
and hides a socket with a narrow neck. A stud stands about 3.3 mm up from the outside of the bottom panel.
When you fold the flap down, the stud **clicks** into the button. Pull the medallion up firmly to open it.
The settings are in the LACE MEDALLION SNAP section of `invitation.scad`. `material` picks the version:
- `"tpu"` (the default): a solid mushroom stud, Ø3.5 mm head through a Ø3.0 mm neck. The rubber itself gives.
- `"rigid"` (PLA / PETG): a split stud, Ø3.6 mm head through a Ø2.9 mm neck, with a 0.7 mm split that flexes like a spring clip.
- If the snap is too tight, raise `neck_d` by 0.1 mm. If it's too loose, lower it by 0.1 mm.

## The lace
The border is built the way real Chantilly-style lace is, working from the outer edge inward:
1. **Scallops:** each scallop holds an openwork fan, with tiny picot points around its rim.
2. **Net:** a fine net, about 0.63 mm threads, carries garland swags between open five-petal flowers, with a bud and leaves on each swag.
3. **Inner edge:** a solid line finished with a beaded row of tiny holes.

Large lace rosettes finish the two bottom corners.

The **whole flap** is lace: an open-petal desert flower in the center, with scrolling vines, open leaves,
buds and smaller flowers trailing to each side, all on fine net.
The **bottom panel**, which is the envelope front when closed, is allover net scattered with small flower sprigs,
so the details card shows through it like a lining.
Every motif and opening has a **raised outline** (0.55 mm wide, 0.4 mm tall) on the outside surface.
This is the corded outline that gives Alençon lace its dimensional look.

**Optional gold outlines:** only the raised outlines, the medallion button and the stud sit above 1.2 mm.
Add a **filament change at 1.2 mm (start of layer 7)** to a gold silk filament for gold-outlined ivory lace.
Every printed strand is at least about 0.45 mm wide, so it prints with a 0.4 mm nozzle.

## Design notes
- **Lace is the art, type is quiet:** only two typefaces, Cinzel capitals and a Great Vibes "&".
- **Small type:** capitals are 2 to 3.3 mm tall.
- **Even letter spacing:** each letter is placed by its real width from the font (`fonts/cinzel_widths.scad`).

## Files
- `stl/envelope_invitation_body.stl`: the whole sheet (ivory / white), one piece
- `stl/envelope_invitation_inlay_gold.stl`: optional 0.6 mm gold inlay for the lettering
- `invitation.scad`: editable source (wording, panel sizes, card size)
- `tools/build.sh`: rebuilds the STLs. `tools/previews.sh` rebuilds the images. `tools/glyph_widths.py` regenerates the letter-width table.

## Test print first
`stl/test_coupon.stl` is a 64 × 93 mm coupon that takes about 30 minutes to print and contains every tricky feature:
a corner of the lace border, a patch of the flap lace, the raised outlines, lettering at 3.3 / 2.5 / 2.0 mm,
one living hinge, and the lace medallion snap. Print it with exactly the settings you plan to use for the invitation.
To try the snap, fold the top panel down along the hinge and press the medallion until it clicks.
`tools/build_test.sh` rebuilds it.

## Printing in TPU 95A with OrcaSlicer
These are starting settings for SUNLU TPU 95A, 1.75 mm, on a **Creality Ender 3 V3 SE** with its stock 0.4 mm nozzle.
In Orca, choose the *Creality Ender-3 V3 SE 0.4 nozzle* printer profile. Check the ranges printed on your spool's label,
because SUNLU's standard and High Speed TPU 95A use different temperatures.
Change one setting at a time on the test coupon.

**Before printing**
- **Dry the filament:** 4 to 6 hours at 50 to 60 °C in a filament dryer, or in an oven at its lowest setting. Damp TPU strings badly, and strings will fill the lace holes.
- **Bed size:** the invitation sheet is 166 × 215 mm, so it fits the Ender 3 V3 SE's 220 × 220 mm bed with a few millimetres to spare. Turn off the skirt and brim, or set the skirt 1 mm away, so they stay on the bed.
- **Orientation:** import the STL as-is. The inside face goes down, and no supports are needed.
- **Bed release:** the Ender 3 V3 SE's stock textured sheet usually releases TPU well once it cools. If a print sticks too hard,
  wipe on a thin layer of glue stick before the next one. Flex the sheet and peel the lace off slowly.
- **Extruder:** the Ender 3 V3 SE feeds filament directly into the hot end (direct drive), which suits TPU.
  Keep the speeds below slow anyway, because fine lace in TPU strings easily.

**Filament settings** (start from Orca's *Generic TPU* profile, then change these)

| Setting | Value |
|---|---|
| Nozzle temperature | 210 °C, and 215 °C for the first layer |
| Bed temperature | 50 °C |
| Max volumetric speed | 3.5 mm³/s |
| Fan | 0 % for the first layer, then 80 to 100 % |
| Retraction length (filament override) | 0.8 mm (direct drive) |
| Retraction speed | 30 mm/s |
| Z-hop | 0, because Z-hop makes TPU string |
| Wipe while retracting | off |

**Process settings**

| Setting | Value | Why |
|---|---|---|
| Layer height / first layer height | **0.2 / 0.2 mm** | The hinges are exactly 2 layers and the engraving exactly 3. |
| Wall generator | **Arachne** | Prints the 0.55 to 0.65 mm lace strands and raised outlines. |
| Wall loops | 2 | |
| Sparse infill density | 100 % | |
| First layer speed | 15 mm/s | |
| Outer / inner wall speed | 20 / 25 mm/s | |
| Infill / top surface speed | 30 / 20 mm/s | |
| Travel speed | 150 mm/s | Fast travel means less oozing across the net holes. |
| Avoid crossing walls | **on** | Keeps travel moves inside the strands, so fewer strings. |
| Elephant foot compensation | 0.15 mm | Stops the first layer from closing the tiny holes and lettering. |
| Ironing | **off** | TPU irons poorly, so the outside surface is left as printed. |
| Seam position | Aligned | |

**What's different in TPU**
- **Hinges:** TPU is ideal for the folds. The hinges flex indefinitely without cracking.
- **Feel:** the whole piece comes out soft and drapey, much more like real lace than stiff plastic.
  If you want a stiffer page, raise `T` in `invitation.scad` from 1.2 to 1.6 mm.
- **Gold lettering:** most automatic multi-filament units, such as the Bambu AMS, can't feed soft TPU, so the two-colour inlay is impractical.
  You can instead add a manual filament change in Orca at a chosen layer (right-click the layer slider, then *Add pause* or *Change filament*).
  Or rub gold wax (for example Rub 'n Buff) into the engraved lettering after printing.

## Folding
1. Tuck the corners of the paper details card into the four slits on the bottom panel.
2. Fold the **bottom panel up** over the middle panel.
3. Fold the **top flap down** over it and press on the seal until it **clicks**.

Once closed, the tips of the details card show in the bottom corners of the envelope front.
It's a nice touch if the card is a colour (blush or terracotta).

## Mailing
It's rigid and a little under 4 mm thick when closed, so in the US it needs the non-machinable surcharge.
You can also put it inside a 7 × 4 in outer envelope or a padded mailer.

Fonts: Great Vibes and Cinzel (SIL Open Font License, Google Fonts).
