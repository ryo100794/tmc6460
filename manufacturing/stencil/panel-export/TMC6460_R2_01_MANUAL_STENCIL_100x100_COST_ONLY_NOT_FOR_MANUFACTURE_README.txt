TMC6460 R2-01 / RP1 S2 T1 / CUT-QUOTE-T1 / 2026-11-30
QUOTATION AND FEASIBILITY REVIEW ONLY - NOT FOR MANUFACTURE - NOT AN ORDER

REQUIRED QUOTE SCOPE
Quote ONE 100 x 100 mm frameless stainless-steel source panel, t=0.10 mm,
with four identical top-side patterns. Include supplier cutting and delivery
of FOUR FULLY SEPARATED NOTCHED PIECES, each with an 8.40 x 6.40 mm bounding
span: one for use and three spares. Include edge finishing and protective
packing. Preserve orientation, dimensions and customer arrangement; no mirroring.
This adopts the 03:45 UTC CUT-QUOTE-C1 delivery intent while replacing that
attachment's older rectangular contours with the current T1 notched contours.
Do not substitute an uncut panel, rectangles or retained tabs as fulfillment.

CUT INSTRUCTIONS
Use TMC6460_R2_01_CUT-QUOTE-T1_FINISHED_CUT_CONTOURS.dxf for finished outside contours.
DXF units are mm, lower-left origin identical to the paste Gerber; X right, Y up.
The FINISHED_CUT layer has FOUR closed 14-vertex polygons and no paste apertures.
Each piece has southeast, west and C202 south notches. The bounding span is
8.40 x 6.40 mm. Piece centres in lower-left coordinates are:
P1 (25,75) USE; P2 (75,75) SPARE 1; P3 (25,25) SPARE 2; P4 (75,25) SPARE 3.
From the upper-left the centres are (25,25), (75,25), (25,75), (75,75).
Dimensions refer to RETAINED PIECES. Supplier to compensate laser kerf and
state finished-outline tolerance, edge quality and flatness. Fully separate
all four pieces, remove burrs and protect them from bending in shipment.
Identify each piece on PACKAGING ONLY; add no text, fiducials, holes or tabs.
If the exact tiny notched pieces cannot be accepted, state the limitation and
quote a proposed alternative separately. Do not silently change the geometry.

QUOTE LINE ITEMS AND PRICE STATUS
1. Source panel and 188 paste openings: previous indicative USD 3.10 for an
   uncut panel is historical only; reconfirm for this exact cut-delivery scope.
2. Finished notched-outline cutting: FOUR pieces, PRICE TO BE QUOTED.
3. Edge finishing and protective packing: state price or inclusion.
4. State lead time, shipping/taxes and the complete total where applicable.
Unanswered charges are not zero. No file-reviewed supplier quote is obtained.
The inherited C1 price reference lists USD 1 per 5 x 5 cm piece, USD 2 per
10 x 10 cm piece and USD 3 per larger piece. It does not quote these 8.40 x
6.40 mm NOTCHED pieces. USD 4 cutting applies only IF the supplier accepts the
USD 1 tier for all four; USD 7.10 is NOT a confirmed total. The 188 openings
remain below the 5,000-opening surcharge threshold cited in that reference.

FILE INTERPRETATION
TMC6460_R2_01_MANUAL_STENCIL_100x100_COST_ONLY_NOT_FOR_MANUFACTURE_F_Paste.gtp
  Current rounded-aperture Gerber: 188 openings, four identical patterns.
TMC6460_R2_01_MANUAL_STENCIL_100x100_COST_ONLY_NOT_FOR_MANUFACTURE_100x100_SHEET_Edge_Cuts.gm1
  Source-panel boundary ONLY. It is not the finished-piece contour.
TMC6460_R2_01_CUT-QUOTE-T1_FINISHED_CUT_CONTOURS.dxf
  Required four finished NOTCHED outlines for cutting feasibility/quotation.
TMC6460_R2_01_manual_stencil_review_drawing.pdf
  Dimensioned review, component clearances and quotation notes, three pages.
manifest.json and verification.json
  Package file identity and independent-geometry verification summary.
Text, arrows and labels are not laser apertures. Use CAD geometry; do not use
printed PDF graphics as a scaled laser toolpath.

APERTURES AND EXACT AREA
Each pattern contains 38 unchanged perimeter apertures and nine EP windows.
The perimeter apertures are 0.25 x 0.75 mm, R0.05, at 1:1.
Each EP window retains 0.95 x 1.55 mm bounds in its local axes and now has
R0.05 mm rounded corners. Webs are 0.30 mm. The exact EP open area per pattern is
9 * [0.95 * 1.55 - (4 - pi) * 0.05^2] = 13.233185835 mm2.
Against the actual rounded EP copper area 20.437853896 mm2,
coverage is 64.7484%. Minimum peripheral area ratio is
0.968331; EP-window area ratio is 2.992076 at 0.10 mm foil.
The old rectangular windows and 64.843% figure are superseded. Preserve all
supplied dimensions/corner radii; no default IC optimization, shrinking,
extension or EP repartitioning. There are zero registration holes and no ears.

CLEARANCE AND ASSEMBLY
The current minimum aperture-to-cut metal border is
0.180 mm, recomputed from this source PCB and these notches.
This is not a qualified gripping allowance. Use microscope alignment and an
external holder. Do not place the full source panel over assembled components.
All fitted bodies and pads are checked against the local metal. Pads additionally
receive a +0.10 mm per-edge assumed fillet envelope; its remaining minimum gap
is 0.050 mm, set by R205. For C202 separately, the pad-to-cut minimum
is 0.225 mm and assumed-fillet-to-cut minimum is
0.125 mm. These are shortest distances to the complete contour,
not distances to just a selected straight edge. The fillet envelope is an
engineering assumption, not a measured or supplier-guaranteed solder-fillet limit. Placement, cutting, flatness and
manual-alignment tolerances are not combined or qualified by these drawings.
U2 has no factory paste openings; factory PCBA stencil and this hand stencil
are separate. A second reflow requires a measured component/paste temperature
profile. All EP thermal vias require nonconductive epoxy filling, planarization
and copper caps; mask plugging/tenting is not a substitute. This snapshot has
9 GND via centres inside EP; no dedicated via apertures are generated.
Verify the manufactured fill/cap surface before printing. No solder-joint,
thermal or printing qualification is implied.

PROVENANCE
T1 integrates current RP1 S2 placement with manufacturer-review corrections.
Only the 38 peripheral apertures retain the original exact geometry; EP
corners and finished cutting geometry have intentionally changed.
Geometry generated UTC: 2026-11-30T04:05:15.214041+00:00
Current source PCB SHA256: e121c63e72ccad46862cfa1d41bcd7a0433a62090d60d0cbd14f3b550c9ba827
Inherited C1 quote-scope archive SHA256:
e209fbfc01ced05837d1bc9d37f19c6c5d7e774734a682da59cfef8d9fde7e91
No vendor message, order, payment or manufacturing release is made here.

SOURCES
https://assets.nexperia.com/documents/data-sheet/PMEG4010CEJ.pdf
https://product.samsungsem.com/mlcc/CL10A105KB8NNN.do
https://product.samsungsem.com/mlcc/CL10A225KO8NNN.do
https://product.samsungsem.com/mlcc/CL10B473KB8NNN.do
https://www.analog.com/en/resources/app-notes/smt-assembly-and-pcb-design-guidelines-for-maxims-standard-wirebonded-quad-flatpack.html
https://jlcpcb.com/help/article/opening-process-standard-of-stencil
https://jlcpcb.com/help/article/instructions-for-stencil-order
https://jlcpcb.com/capabilities/pcb-stencil-manufacturing
https://jlcpcb.com/help/article/via-in-pad-pofv-guide
https://jlcpcb.com/help/article/when-will-additional-charges-apply-to-smt-stencils
https://jlcpcb.com/help/article/combine-multiple-pcb-designs-onto-one-smt-stencil
