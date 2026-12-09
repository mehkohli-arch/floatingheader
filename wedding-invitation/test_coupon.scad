// ============================================================================
//  Printer test coupon for the lace envelope invitation (about 64 x 92 mm).
//  It uses the invitation's own modules, so everything prints exactly as it
//  will on the real piece:
//    - a corner of the lace border: fan scallops, picots, net, garlands,
//      beaded edge and a corner rosette
//    - a patch of the flap lace with the desert flower
//    - the raised outlines (cordonnet) on the top face
//    - engraved capitals at the three smallest sizes used (3.3 / 2.5 / 2.0 mm)
//    - one living hinge (first two layers), and
//    - the lace medallion snap: fold the top panel down and press until it clicks
//
//  Print it exactly like the invitation: face down, no supports.
//  Build: tools/build_test.sh
// ============================================================================

use <invitation.scad>
include <fonts/cinzel_widths.scad>
use <fonts/GreatVibes-Regular.ttf>
use <fonts/Cinzel.ttf>

part = "2d_inside";

// copies of the invitation's settings that the coupon needs at top level
T = 1.2;  hinge_t = 0.4;  deboss = 0.6;  text_grow = 0.16;
sr = 5.2;  lace_w = 17;  rose_r = 8;  fold_rim = 2.5;
hex_p = 2.25;  hex_hole = 1.62;  seal_r = 13.5;  cord_w = 0.55;  cord_h = 0.4;
caps_font = "Cinzel";  script_font = "Great Vibes";
em_k = 1.3563;

// coupon layout (view coords: looking at the inside face)
CW = 64;  X0 = -CW/2;
A_h = 50;                 // bottom panel (like the envelope front)
g   = 2.5;                // hinge gap
B_a = A_h + g;  B_h = 39.5;  B_b = B_a + B_h;   // top panel (like the flap)
f   = A_h + g/2;          // fold line
stud_p = [12, 25];                      // stud on panel A
med_p  = [stud_p[0], 2*f - stud_p[1]];  // where the medallion sits on panel B

// the invitation's medallion and stud are placed at fixed points; these
// shift them to the coupon's points
inv_seal_c = inv_seal();  inv_stud_c = inv_stud();

module panelA() translate([X0, 0]) square([CW, A_h]);
module panelB() translate([X0, B_a]) square([CW, B_h]);

edges = [
    [[X0, 0], [-X0, 0],     2*rose_r, 0, [0, 25]],   // bottom
    [[X0, 0], [X0, A_h],    2*rose_r, 0, [0, 25]]    // left
];
module lace_c(mode) for (e=edges) on_edge(e) lace_run(norm(e[1]-e[0]) - e[2] - e[3], mode);
corner = [X0 + rose_r, rose_r];

module keepA() translate([X0, 0]) square([CW, A_h - fold_rim]);
flapnet = [[X0 + 4, B_a + 4], [-4, B_b - 4]];
module flap_patch() difference() {
    translate(flapnet[0]) square(flapnet[1] - flapnet[0]);
    translate(med_p) circle(seal_r + 3);
}
fl_c = [-14.5, B_a + 19];

module outline() {
    difference() {
        union() { panelA(); panelB(); }
        lace_c("strip");
        translate(corner) square(2*rose_r + 0.02, center=true);
    }
    intersection() { union() { lace_c("scallop"); translate(corner) rosette("disc"); } offset(0.7) panelA(); }
}

module through_c() {
    intersection() {
        keepA();
        union() {
            difference() {
                intersection() { lace_c("net"); net_holes(X0, -X0, 0, A_h); }
                lace_c("motifs");
                translate(corner) rosette("disc");
            }
            lace_c("motif_holes");
            lace_c("holes");
            lace_c("beads");
        }
    }
    translate(corner) rosette("holes");
    difference() { intersection() { flap_patch(); net_holes(X0, -X0, B_a, B_b); } translate(fl_c) desert_flower(6.6); }
    intersection() { flap_patch(); translate(fl_c) desert_flower(6.6, true); }
    translate(med_p - inv_seal_c) medallion("holes");
}

module sheet() clean() difference() { outline(); through_c(); }

// engraved test lettering on panel A, three sizes
module letters() offset(r=text_grow) {
    translate([9.5, 0]) {
        caps("MEHER", 3.3, 44.5, 1.25);
        caps("MAY 20, 2027", 2.5, 38.6, 1.1);
        caps("VALLEY OF FIRE", 2.0, 33.6, 0.85);
    }
}

module cord() intersection() {
    sheet();
    union() {
        ring_out(cord_w) { lace_c("holes"); translate(corner) rosette("holes"); translate(med_p - inv_seal_c) medallion("holes");
                           intersection() { keepA(); lace_c("motif_holes"); } }
        ring_in(cord_w) intersection() { keepA(); lace_c("motifs"); }
        ring_in(cord_w) intersection() { flap_patch(); translate(fl_c) desert_flower(6.6); }
        ring_out(cord_w) intersection() { flap_patch(); translate(fl_c) desert_flower(6.6, true); }
        ring_in(cord_w + 0.1) union() { lace_c("scallop"); translate(corner) rosette("disc"); }
        translate(med_p) difference() { circle(seal_r + 2.9, $fn=96); circle(seal_r + 2.9 - cord_w, $fn=96); }
    }
}

module hinge2d() translate([X0 + 6, A_h - 2.5]) square([CW - 12, g + 5]);

module to_print() translate([0, -B_b/2]) mirror([1,0]) children();

if (part == "layer_face")  to_print() linear_extrude(deboss) difference() { sheet(); letters(); translate(med_p) circle(d=4.4, $fn=40); }
if (part == "layer_main")  to_print() translate([0,0,deboss - 0.02]) linear_extrude(T - deboss + 0.02) sheet();
if (part == "layer_hinge") to_print() linear_extrude(hinge_t) hinge2d();
if (part == "layer_cord")  to_print() translate([0,0,T - 0.01]) linear_extrude(cord_h + 0.01) clean() cord();
if (part == "layer_seal")  to_print() translate([med_p[0] - inv_seal_c[0], med_p[1] - inv_seal_c[1], 0]) button3d();
if (part == "layer_stud")  to_print() translate([stud_p[0] - inv_stud_c[0], stud_p[1] - inv_stud_c[1], 0]) stud3d();
if (part == "inlay")       to_print() linear_extrude(deboss) intersection() { letters(); sheet(); }

if (part == "2d_inside")   sheet();
if (part == "2d_engraved") intersection() { letters(); sheet(); }
if (part == "2d_hinge")    hinge2d();
if (part == "2d_cord")     cord();
