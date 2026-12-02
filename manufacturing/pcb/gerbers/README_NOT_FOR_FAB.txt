TMC6460 R2-01 RP1 S2 T1 / ENGINEERING REVIEW / NOT FOR FABRICATION

回路図・PCB・部品表を同期した設計修正版です。製造承認や発注を示すデータではありません。
設計ルール検査の残存事項と受入条件は同梱レビューを参照してください。

Outline: 22 x 32 mm; nominal order thickness 1.6 mm; 6 copper layers.
Stackup: JLC06161H-3313, NanYa NP-155F. Exact layer thicknesses are in
stackup_and_usb_90ohm.json. L2 (In1.Cu) and L5 (In4.Cu) are GND reference planes.
Outer copper: 1 oz; inner: 0.5 oz; finish ENIG.
The live template core/copper sum is 1.5384 mm. Confirm the actual finished
thickness, material, copper plating and impedance against the approved CAM stack.
USB differential impedance: 90 ohm +/-10% on the specified stack.
Main B.Cu pair W/G=0.14/0.14 mm; short F.Cu neck W/G=0.13/0.14 mm.
The calculated uniform-line values are 89.07/91.79 ohm. Local pads, ESD fanout,
via discontinuities and full channel performance are not covered by those values.
Minimum signal via copper/drill: 0.40/0.20 mm. Other vias include 0.50/0.20
and 0.60/0.30 mm. Via in pad must be epoxy filled and copper capped.
Do not substitute open vias or soldermask plugging. Requote the changed process.

75 fitted SMT placements on TOP. BOM/CPL exclude U2, J2, J3 (hand fitted),
R403 (DNP), TP1..TP4 and JBOOT (PCB contacts). Rear has four bare SWD lands.
Factory F.Paste excludes every non-JLCPCB item. Use the separate revised manual
TMC6460 stencil only after its custom-cut tolerances and process are accepted.
CPL origin: board lower-left (native coordinate 0,32 mm); X right, Y up.
CPL rotation: native KiCad orientation. Verify supplier model pin 1 and rotation
for all replacements, especially U6/U7/Q101/Q301/D102/D303/D304, before assembly.

Old estimates do not cover this revision. Component availability, 0.40 mm vias,
impedance control and custom stencil cutting require a new accepted quotation.
No purchase or manufacturing order has been made by this export.

PCB SHA256: e121c63e72ccad46862cfa1d41bcd7a0433a62090d60d0cbd14f3b550c9ba827
Component manifest SHA256: d25b580a8f25460e61a32825109f9a3998f7f7b04853ea99047f847cd533fcb5

T1: U2 soldermask expansion is +0.05 mm per side. Use current CPL after TMC passive relocation.
Manual EP stencil windows have R0.05 mm corners; coverage is 64.7484%. The four-pattern sheet remains separate.
Additional 0.40/0.20 mm vias in/touching pads require resin fill, planarization and copper capping:
  C201.2 GND (7.600,17.350), C202.2 GND (10.725,18.400), R201.2 GND (8.400,16.325), C208.1 VCP (7.000,7.900).
These coordinates are native PCB top-view mm, not lower-left CPL coordinates.
