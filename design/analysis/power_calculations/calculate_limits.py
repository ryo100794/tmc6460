"""Reproduce conditional engineering checks for the RP power fixes.

Manufacturer limits, typical curves and imposed design/qualification limits are
kept separate. This is not a substitute for hardware qualification.
"""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent


def interp(points, x):
    pts = sorted((float(p['x']), float(p['y'])) for p in points)
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return y0 + (y1-y0)*(x-x0)/(x1-x0)
    return pts[-1][1]


def cap_curve(name, nominal, voltages):
    raw = json.loads((ROOT/'sources'/f'{name}_curves.json').read_text())
    data = next(g for g in raw if g['graphType'] == 'DCBias')['selectPartsList'][0]['chartList'][0]['data']
    return {str(v): {'typical_change_percent': interp(data, v),
                     'typical_capacitance_F': nominal*(1+interp(data, v)/100)}
            for v in voltages}


curves = {
    'C309_CL10B224KB8NNNC': cap_curve('samsung_CL10B224', 220e-9, [0, 13.9, 15]),
    'C302_C303_each_CL21A226MOQNNNE': cap_curve('samsung_CL21A226', 22e-6, [0, 3.3, 3.6]),
}

# Nominal values and tolerance envelopes. The 12 V system range is explicitly
# assumed +/-10%; existing SMF15A clamp is used only as a voltage stress case.
rt = 220_000.0
rb = 10_000.0
# +/-1% initial resistance plus a rounded margin for100ppm/K over65K.
resistor_design_tolerance = .017
rt_min, rt_max = rt*(1-resistor_design_tolerance), rt*(1+resistor_design_tolerance)
rb_min, rb_max = rb*(1-resistor_design_tolerance), rb*(1+resistor_design_tolerance)
vm_normal_min, vm_normal_max, vm_stress = 10.8, 13.2, 24.4
vdd_measure_min = 3.15
ron_25c = 13.0
scale = (rt+rb)/rb
v_adc_normal_max = vm_normal_max*rb_max/(rt_min+rb_max)
v_adc_12_min = 12*rb_min/(rt_max+rb_min+ron_25c)
v_adc_12_max = 12*rb_max/(rt_min+rb_max)

# These are imposed board acceptance limits, not undocumented device specs.
# No intentional output capacitor is installed at the MCU/source node.
i_rail_max = .5
c_rail_min = 10e-6
fall_rate_max = i_rail_max/c_rail_min
c_lag_max = 100e-12  # source-node capacitance not following the gate/IOVDD
c_ds_budget = 100e-12
c_gs_budget = 200e-12
i_off_budget = 15e-6
c_filter_min = 5e-9
c_filter_max = 10e-9*1.10*1.15
drain_slew_max = vm_stress/(rt_min*c_filter_min)

# At Vs >= Vg, Vgs <= 0, so channel conduction is absent and the node is
# governed by leakage and displacement currents. At the abs-max boundary
# Vs = Vg+0.5 >= 0.5, pull-down current must exceed these source currents.
i_tracking = i_off_budget+c_lag_max*fall_rate_max+c_ds_budget*drain_slew_max
tracking_bound = rb_max*i_tracking
boundary_sink = .5/rb_max
negative_displacement = c_gs_budget*fall_rate_max+c_ds_budget*drain_slew_max
negative_bound_unclamped = rb_max*negative_displacement

# C120 can be at VM before restart. A conservative two-stage settling estimate
# uses Vth(max) only in its specified 25 C test condition and is therefore an
# estimate, with 20 ms firmware wait kept as the qualification requirement.
vth_max_25 = 1.5
vs_discharge = vdd_measure_min-vth_max_25
drain_target = vdd_measure_min
source_sink_min = vs_discharge/rb_max
vm_feed_max = (vm_stress-drain_target)/rt_min
net_discharge_min = source_sink_min-vm_feed_max
discharge_estimate = c_filter_max*(vm_stress-drain_target)/net_discharge_min
settling_tau = (rt_max*rb_max/(rt_max+rb_max))*c_filter_max

# USB headroom is calculated at INPUT current, not 3.3 V output current.
vbus_min = 4.35
usb_input_max = .5
mos_ron_qualification = .2
pcb_path_resistance_max = .1
lm74700_full_on_threshold_max = .057
q_drop = max(usb_input_max*mos_ron_qualification, lm74700_full_on_threshold_max)
pcb_drop = usb_input_max*pcb_path_resistance_max
buck_input_min = vbus_min-q_drop-pcb_drop
buck_vin_operating_min = 3.8
vout_nom = .8*(1+196/62)
# AP63200's CCM VFB is0.792..0.808V across specified range. A2% reference
# budget (including allowance beyond that limit) and1.7% resistor budget are
# used for the power estimate; do not misquote2% as the datasheet specification.
vout_max = .8*1.02*(1+196*(1+resistor_design_tolerance)/(62*(1-resistor_design_tolerance)))
vout_min = .8*.98*(1+196*(1-resistor_design_tolerance)/(62*(1+resistor_design_tolerance)))
efficiency_floor_qualification = .8
usb_output_budget = .45
usb_controller_current_budget = .0002
usb_current_for_output = vout_max*usb_output_budget/(efficiency_floor_qualification*buck_input_min)+usb_controller_current_budget

vm_input_budget = .22
d303_vf_budget = .6  # engineering temperature budget, not a 25 C-only max claim
d303_power = vm_input_budget*d303_vf_budget
d303_theta = 350
ambient_max = 85
charge_cap_typ = curves['C309_CL10B224KB8NNNC']['13.9']['typical_capacitance_F']
charge_cap_design_estimate = charge_cap_typ*.9*.85*.9  # tolerance, X7R, aging reserve
rail_cap_typ_each = curves['C302_C303_each_CL21A226MOQNNNE']['3.6']['typical_capacitance_F']
rail_cap_design_estimate = 2*rail_cap_typ_each*.8*.85*.9

result = {
    'status': 'CONDITIONAL_DESIGN_CHECK; no bench test, no order, no manufacturing release',
    'revision': 'RP_POWER_FIX1_2026-11-30',
    'scope': 'Normal power-up/down and USB/VM changeover; not arbitrary instantaneous shorts on +3V3.',
    'guarantee_classes': {
        'manufacturer_limit': 'Value is limited in the cited datasheet under its stated test conditions.',
        'typical_reference': 'Manufacturer typical curve; not a guaranteed lot bound.',
        'qualification_limit': 'Design acceptance condition imposed here, to be established on the integrated board.'
    },
    'adc': {
        'parts': {'Q101': 'NX3020NAKW,115', 'R120': '220kohm +/-1%', 'R121': '10kohm +/-1%',
                  'C120': '10nF50V drain-side only', 'D102': 'RB751S40T1G ground-to-ADC clamp'},
        'manufacturer_limits': {
            'Q101_VDS_V': 30, 'Q101_VGS_abs_V': 20,
            'Q101_IDSS_max_A_25C_at_VDS30_VGS0': 1e-6,
            'Q101_IDSS_max_A_150C_at_VDS30_VGS0': 10e-6,
            'Q101_Ron_max_ohm_25C_at_VGS2p5_ID10mA': ron_25c,
            'Q101_Ciss_max_F_25C_at_VDS10_VGS0_1MHz': 20e-12,
            'Q101_total_gate_charge_max_C_at_VDS15_VGS4p5_25C': .44e-9,
            'D102_C_max_F_25C_at_reverse1V': 2.5e-12,
            'D102_Vf_max_V_at1mA_25C': .37,
            'D102_reverse_current_max_A_at30V_25C': .5e-6,
            'RP_standard_GPIO_abs_positive_V': 'IOVDD+0.5',
            'RP_standard_GPIO_abs_negative_V': -.5,
            'RP_GPIO_input_leakage_max_A_operating': 1e-6
        },
        'normal_measurement': {
            'VM_range_assumed_V': [vm_normal_min, vm_normal_max],
            'IOVDD_min_V': vdd_measure_min,
            'resistor_total_design_fraction_tolerance_each': resistor_design_tolerance,
            'resistor_tolerance_basis': '1% initial plus rounded100ppm/K times65K allowance; total1.7% each in opposite directions.',
            'nominal_scale_VM_per_ADC': scale,
            'nominal_ADC_V_at_VM12': 12/scale,
            'ADC_V_at_VM12_with_resistor_tolerance_and_25C_Ron': [v_adc_12_min, v_adc_12_max],
            'max_ADC_V_in_normal_VM_range_resistor_tolerance': v_adc_normal_max,
            'min_VGS_in_normal_range_V': vdd_measure_min-v_adc_normal_max,
            'Q101_25C_Ron_fraction_of_total_divider': ron_25c/(rt+rb+ron_25c),
            'ADC_counts_nominal_at12V_12bit_Vref3p3': (12/scale)/3.3*4095,
            'leakage_note': 'FET, clamp and MCU leakage plus ADC gain/offset remain measurement errors; this is a VM monitor, not a precision calibrated voltmeter.',
            'firmware_wait_after_IOVDD_valid_s': .020,
            'startup_discharge_estimate_s_25C_model_at_VM24p4': discharge_estimate,
            'linear_settling_tau_max_s': settling_tau,
            'startup_note': 'C120 can charge to VM during off state. Follower action limits restart voltage to below the gate supply; ignore early ADC values. 20ms is an acceptance condition, not a datasheet timing guarantee.'
        },
        'poweroff_static': {
            'ADC_V_from_IDSS25C_only_max': 1e-6*rb_max,
            'ADC_V_from_IDSS150C_only_max': 10e-6*rb_max,
            'ADC_V_from_total_design_leakage_budget': i_off_budget*rb_max,
            'VM_stress_V': vm_stress,
            'Q101_drain_voltage_margin_to30V': 30-vm_stress,
            'interpretation': 'No intentional diode clamp into3V3. Source-to-drain body diode faces toward raw/VM; gate leakage is not claimed zero.'
        },
        'normal_ramp_envelope': {
            'qualification_limits': {
                'total_3V3_capacitance_effective_min_F': c_rail_min,
                '3V3_discharge_current_max_A': i_rail_max,
                '3V3_fall_slew_max_V_per_s': fall_rate_max,
                'source_node_lag_capacitance_max_F': c_lag_max,
                'source_drain_coupling_capacitance_budget_F': c_ds_budget,
                'source_gate_coupling_capacitance_budget_F': c_gs_budget,
                'total_positive_leakage_budget_A': i_off_budget,
                'C120_effective_min_F': c_filter_min,
                'C120_effective_max_F': c_filter_max,
                'VM_stress_max_V': vm_stress,
                'ambient_C': [-40, 85]
            },
            'raw_drain_external_positive_slew_max_V_per_s': drain_slew_max,
            'positive_source_current_budget_A': i_tracking,
            'R121_sink_current_at_ADC_minus_IOVDD0p5_A': boundary_sink,
            'ADC_minus_IOVDD_boundary_bound_V': tracking_bound,
            'positive_abs_margin_V': .5-tracking_bound,
            'negative_capacitive_bound_without_D102_V': -negative_bound_unclamped,
            'negative_abs_margin_without_D102_V': .5-negative_bound_unclamped,
            'method': 'At Vs>=Vg, Vgs<=0. The input can only receive the leakage and displacement-current budget. R121 removes more current at the+0.5V boundary than this sum, so that boundary is not crossed if initial conditions and slew/capacitance limits hold. D102 additionally shunts negative current to ground.',
            'unverified_items': ['Capacitance budgets across actual MOS voltage/temperature must be confirmed; Ciss20pF is specified only at its stated condition.',
                                 'The15uA total leakage budget is an engineering envelope; IDSS10uA is specified at150C, and intermediate supply behavior is inferred from the discrete MOS circuit, not an IC powered-off guarantee.',
                                 'Samsung curves are typical. Establish total effective3V3 C>=10uF and raw C120>=5nF.',
                                 'No direct rail-short/fault or unlimited-dv/dt assertion is made.']
        }
    },
    'usb': {
        'parts': {'U7': 'LM74700QDBVRQ1', 'Q301': 'DMT6012LFDF-7', 'D303': 'PMEG4010CEJ,115',
                  'C308': '100nF50V0402', 'C309': '220nF50V0603 VCAP-to-ANODE', 'D304': 'TPD1E10B06DPYR'},
        'manufacturer_limits': {
            'LM74700_POR_rising_max_V': 3.9,
            'LM74700_recommended_CATHODE_max_V': 60,
            'LM74700_abs_CATHODE_minus_ANODE_max_V': 75,
            'LM74700_charge_pump_turnoff_max_V': 13.9,
            'LM74700_forward_regulation_max_V': .029,
            'LM74700_full_conduction_threshold_max_V': lm74700_full_on_threshold_max,
            'LM74700_reverse_turnoff_max_s_test_condition_12V': .75e-6,
            'LM74700_chargepump_cap_effective_min_F': 100e-9,
            'LM74700_ANODE_cap_effective_min_F': 22e-9,
            'LM74700_CATHODE_cap_effective_min_F': 100e-9,
            'Q301_VDS_V': 60, 'Q301_VGS_abs_V': 20,
            'Q301_Ron_max_ohm_at_VGS4p5_25C': .021,
            'Q301_Ron_max_ohm_at_VGS10_25C': .014,
            'Q301_body_diode_continuous_A': 2.1,
            'Q301_body_diode_Vf_max_V_at1A_25C': 1.2,
            'Q301_RthetaJA_K_per_W_standard_pad': 131,
            'D304_reverse_standoff_V': 5.5,
            'D304_clamp_max_V_at1A8_20us': 10,
            'D304_clamp_max_V_at5A8_20us': 14,
            'AP63200_operating_input_min_V': buck_vin_operating_min
            ,'AP63200_CCM_FB_min_V': .792, 'AP63200_CCM_FB_max_V': .808
        },
        'qualification_limits': {'VBUS_min_at_board_V': vbus_min,
                                 'USB_input_current_max_A': usb_input_max,
                                 'Q301_effective_Ron_max_ohm_over_temperature': mos_ron_qualification,
                                 'USB_power_trace_resistance_max_ohm': pcb_path_resistance_max,
                                 'buck_efficiency_floor_for_current_budget': efficiency_floor_qualification,
                                 'USB_3V3_output_current_budget_A': usb_output_budget},
        'minimum_BUCK_VIN_V': buck_input_min,
        'headroom_above_AP63200_min_V': buck_input_min-buck_vin_operating_min,
        'Q301_worst_loss_in_design_envelope_W': usb_input_max**2*mos_ron_qualification,
        'Q301_temperature_rise_estimate_K': usb_input_max**2*mos_ron_qualification*131,
        '3V3_feedback_nominal_V': vout_nom,
        '3V3_design_budget_min_V_ref2pct_res1p7pct': vout_min,
        '3V3_design_budget_max_V_ref2pct_res1p7pct': vout_max,
        '3V3_budget_note': '2% reference allowance used as conservative engineering budget; datasheet CCM FB limit is1%, not2%. Resistor1.7% includes initial1% and temperature allowance.',
        'USB_input_estimate_for_output_budget_A': usb_current_for_output,
        'USB_input_margin_below0p5A': .5-usb_current_for_output,
        'VM_transient_reverse_stress_at_USB0_V': vm_stress,
        'Q301_VDS_stress_margin_V': 60-vm_stress,
        'LM74700_cathode_recommended_stress_margin_V': 60-vm_stress,
        'Q301_VGS_rating_margin_to_chargepump_max_V': 20-13.9,
        'startup_note': 'At4.35V the controller exceeds3.9V startup max. The external body diode can initially leave AP63200 below3.8V; charge-pump-driven MOS conduction then raises BUCK_VIN. Do not assert full3V3 regulation before gate establishment.',
        'reverse_note': 'No intentional DC power feed from VM/BUCK_VIN toUSB. Semiconductor reverse leakage and finite switching transients remain; do not call leakage exactly zero.',
        'inrush_note': 'LM74700 plus oneMOS is not an inrush limiter. Verify USB attach inrush and source voltage droop, and use allowed USB current only after enumeration/type-C current determination.',
        'unverified_items': ['Q301 temperature Ron0.2ohm acceptance envelope; datasheet max21mohm is25C only.',
                             'USB power/current, switching transient and inrush must be measured on board.',
                             'TVS ratings are component waveform ratings, not an assembled-board IEC compliance claim.']
    },
    'vm_diode': {
        'D303': 'PMEG4010CEJ,115', 'pin1': 'BUCK_VIN cathode', 'pin2': 'VM anode',
        'manufacturer_reverse_rating_V': 40, 'manufacturer_nominal_current_A_at_Tsp_le55C': 1,
        'manufacturer_Vf_max_V_at0p5A25C': .49,
        'qualification_input_current_max_A': vm_input_budget,
        'qualification_forward_drop_budget_V': d303_vf_budget,
        'power_budget_W': d303_power,
        'junction_temperature_estimate_C_at85C_standard_pad': ambient_max+d303_power*d303_theta,
        'margin_to150C_junction_K': 150-(ambient_max+d303_power*d303_theta),
        'caution': 'The1A headline is not a1A-at85C board rating. D303 carries only converter input current, never motor VM current. Thermal resistance assumes stated manufacturer reference footprint; verify integrated layout.'
    },
    'capacitors': {
        'source': 'Manufacturer Samsung product pages, embedded datasheetData retrieved2026-11-30.',
        'typical_curves': curves,
        'sorting_note': 'Manufacturer point arrays include appended out-of-order points. Points sorted numerically before interpolation.',
        'C309_estimate_with_tolerance_X7R_10pct_aging_reserve_F': charge_cap_design_estimate,
        'C309_margin_over100nF_estimate_F': charge_cap_design_estimate-100e-9,
        'C302_plus_C303_estimate_3p6V_tolerance_X5R_10pct_aging_reserve_F': rail_cap_design_estimate,
        'C302_plus_C303_margin_over10uF_estimate_F': rail_cap_design_estimate-10e-6,
        'interpretation': 'Combining typical DC-bias curves with tolerance/temperature reserves is an engineering estimate, not an unconditional supplier worst-case guarantee. Effective-capacitance acceptance limits remain explicit.',
        'existing_C302_C303_lifecycle': 'Samsung listsCL21A226MOQNNN asNRND and recommendsCL21A226MOYNNN. No automatic substitution in this patch.'
    }
}

assert vdd_measure_min-v_adc_normal_max >= 2.5
assert tracking_bound < .5
assert negative_bound_unclamped < .5
assert buck_input_min > buck_vin_operating_min
assert usb_current_for_output < .5
assert charge_cap_design_estimate > 100e-9
assert rail_cap_design_estimate > c_rail_min

(ROOT/'worst_case_calculations.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
(ROOT/'capacitor_dc_bias.json').write_text(json.dumps({'classification': 'Typical manufacturer curves only', 'curves': curves}, indent=2)+'\n')
print(json.dumps({'ADC_scale': scale, 'ADC_12V': 12/scale,
                  'ADC_min_VGS_normal': vdd_measure_min-v_adc_normal_max,
                  'ADC_tracking_bound_V': tracking_bound,
                  'ADC_negative_bound_without_clamp_V': -negative_bound_unclamped,
                  'BUCK_VIN_min_V': buck_input_min,
                  'USB_input_A_at_output0p45A': usb_current_for_output,
                  'C309_derated_typical_nF': charge_cap_design_estimate*1e9,
                  'rail_derated_typical_uF': rail_cap_design_estimate*1e6,
                  'D303_Tj_estimate_C': ambient_max+d303_power*d303_theta}, indent=2))
