Rebuild the T1 hand-stencil package from its exact source snapshot

Requirements: KiCad 9 pcbnew and kicad-cli, Python 3 with ReportLab,
Poppler pdfinfo/pdftoppm/pdfunite, and the system Open Sans font files.

Run from the stencil directory:
/usr/bin/python3 regenerate/build_manual_stencil.py --board source_snapshot.kicad_pcb --out regenerated
/usr/bin/python3 regenerate/validate_notched_stencil.py --out regenerated

The validator reads only the source snapshot and artifacts in its --out
folder. The original 38 peripheral apertures per pattern are unchanged.
Each of nine EP windows retains its 0.95 x 1.55 mm bounding dimensions and
center, but now has R0.05 mm corners. Exact rounded open-area coverage is
64.7484119525%. All four patterns are identical translations. The historical
baseline_stencil_geometry.json is deliberately retained for comparison and
must not be used as current manufacturing geometry.

The supplied source snapshot has a closed 14-vertex Dwgs.User contour.
There are southeast, west and south cutouts. The C202 south cut spans
X9.850..11.250 mm, with its north edge at Y16.000 mm in PCB coordinates.
No registration holes or ears are added. The source panel remains
100 x 100 x 0.10 mm, with 188 paste apertures and four finished cut contours.
The requested delivery is FOUR COMPLETELY SEPARATED finished pieces, not an
uncut panel. C1 quote-scope intent is preserved; its old rectangular cut
geometry is superseded. The four-piece finished-cut DXF uses source-panel
lower-left coordinates. The separate local_cut_review DXF is one piece and
uses the local lower-left coordinate transform printed in its README.

All fitted top-side parts have body/pad envelopes in the geometry JSON.
An extra 0.10 mm per edge is applied to pads as an assumed solder-fillet
allowance. This is an engineering assumption, not a supplier-guaranteed or
measured fillet size. Reported clearances are shortest distances to the
complete contour, not just one selected straight edge. Component placement,
cutting, flatness and optical alignment tolerances are not qualified.

Do not apply the guide patch to this final snapshot again.
apply_stencil_outline.py is retained for a deliberate, separately reviewed
rebuild after placement changes. It changes only Dwgs.User guide blocks and
verifies that every other top-level board block is byte-identical. The main
PCB is owned by the project integrator; this stencil generation does not
modify it. outline_patch_history.json separates the obsolete RP1 S2 record from the
current T1 guide pointer; regenerate/outline_patch.json records the T1
guide application.

The main quote archive includes current paste, source-panel outline,
four-piece finished-cut DXF, three-page PDF, README, manifest and verification.
The validator refreshes the inner manifest and ZIP only after its checks pass.
Visual review of all three rendered PDF pages remains a separate required step.
The source hash and final visual-review record are in stencil_handoff.json.

Generation and geometry checks do not authorize manufacture. Custom cutting,
foil border/flatness, filled and capped vias, holder/alignment repeatability,
and solder printing/reflow still require process acceptance. No order placed.
