#!/usr/bin/env bash
# Builds the printer test coupon: stl/test_coupon.stl (+ optional gold inlay).
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d); mkdir -p stl
for p in layer_face layer_main layer_hinge layer_cord layer_seal layer_stud inlay; do
  openscad -q -o "$tmp/$p.stl" -D "part=\"$p\"" test_coupon.scad; done
python3 tools/merge.py stl/test_coupon.stl "$tmp"/layer_{face,main,hinge,cord,seal,stud}.stl
python3 tools/merge.py stl/test_coupon_inlay_gold.stl "$tmp/inlay.stl"
rm -rf "$tmp"
