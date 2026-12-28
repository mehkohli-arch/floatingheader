# Work in progress: Chantilly lace experiments (not the current design)

These are lace-layer experiments from the design session. They were **not** adopted.
The current design is `../../invitation.scad`.

- `invitation.scad`: invitation source with a whole-cell net and eyelet motifs, wired to include `build/lace_sheet.scad`.
- `tools/chantilly.py`: Python (shapely) generator for a Chantilly-style lace layer. Writes `build/lace_sheet.scad`.
- `test_coupon.scad`: coupon updated for the whole-cell net version.

Next step agreed with the client: trace the lace from a reference photo instead of generating it procedurally.
