#!/usr/bin/env python3
"""Verify annotation-only T1 schematic changes independently of its generator."""
from pathlib import Path
import hashlib
import importlib.util
import json
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / 'review/tmc_t1_circuit'
BASELINE = AUDIT / 'baseline'
NAME = 'TMC6460_R2_01'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def net_sets(path):
    root = ET.parse(path).getroot()
    return {
        net.attrib['name']: sorted((n.attrib['ref'], n.attrib['pin']) for n in net.findall('node'))
        for net in root.find('nets')
    }


def without_uuids(value):
    if not isinstance(value, list):
        return value
    return [without_uuids(x) for x in value if not (isinstance(x, list) and x and x[0] == 'uuid')]


def main():
    spec = importlib.util.spec_from_file_location('schematic_parser', ROOT / 'engineering/build_schematic.py')
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    components = json.loads((ROOT / 'review/components.json').read_text())
    old_nets = net_sets(BASELINE / 'review/schematic.net.xml')
    new_nets = net_sets(ROOT / 'review/schematic.net.xml')
    wire_checks = []
    for old in sorted((BASELINE / 'cad').glob('*.kicad_sch')):
        new = ROOT / 'cad' / old.name
        a, b = builder.parse_sx(old.read_text()), builder.parse_sx(new.read_text())
        groups = ['wire', 'junction', 'label', 'global_label', 'hierarchical_label', 'no_connect']
        same = all(
            sorted(json.dumps(without_uuids(x), sort_keys=True) for x in builder.fields(a, kind))
            == sorted(json.dumps(without_uuids(x), sort_keys=True) for x in builder.fields(b, kind))
            for kind in groups
        )
        wire_checks.append({'sheet': old.name, 'electrical_graphics_unchanged': same})
    old_fw = json.loads((BASELINE / 'review/firmware_requirements.json').read_text())
    new_fw = json.loads((ROOT / 'review/firmware_requirements.json').read_text())
    retained_fields = [k for k in old_fw if k not in ['revision', 'status', 'implementation_status']]
    fw_changed = [k for k in retained_fields if old_fw[k] != new_fw.get(k)]
    native_notes = '\n'.join((ROOT / 'cad' / (NAME + '_' + s + '.kicad_sch')).read_text()
                             for s in ['Motor_Power', 'Host_Feedback'])
    required_notes = [
        'USE_INTERNAL_R_REF = 0', 'reinitialize the ADC', 'internal clock only',
        'never remap it to BRAKE or DIRECT_OUT', 'FAULTN mask resets to 0',
        'Never assert SLEEPN while the motor is moving', '3.3 V push-pull feedback',
        'Keep DRV_EN low', 'SYS_READY_STATE', 'firmware is not implemented',
    ]
    missing_notes = [s for s in required_notes if s not in native_notes]
    with tempfile.TemporaryDirectory(prefix='tmc_t1_circuit_verify_') as temp:
        t = Path(temp)
        shutil.copytree(ROOT / 'cad', t / 'cad')
        pcb = t / 'cad' / (NAME + '.kicad_pcb')
        pcb_snapshot_hash = sha(pcb)
        commands = [
            ['kicad-cli', 'sch', 'erc', '--format', 'json', '--output', str(t / 'erc.json'), str(pcb.with_suffix('.kicad_sch'))],
            ['kicad-cli', 'pcb', 'drc', '--schematic-parity', '--format', 'json', '--output', str(t / 'drc.json'), str(pcb)],
        ]
        for command in commands:
            result = subprocess.run(command, capture_output=True, text=True)
            if result.returncode:
                raise RuntimeError(result.stdout + result.stderr)
        erc = json.loads((t / 'erc.json').read_text())
        drc = json.loads((t / 'drc.json').read_text())
        shutil.copy2(t / 'erc.json', AUDIT / 'native_erc.json')
        shutil.copy2(t / 'drc.json', AUDIT / 'native_parity_drc.json')
        pcb_script = '''import pcbnew,json,sys
b=pcbnew.LoadBoard(sys.argv[1]);d={}
for f in b.GetFootprints():
 for p in f.Pads():
  if p.GetNumber():d.setdefault(f.GetReference()+'.'+p.GetNumber(),set()).add(p.GetNetname() or None)
print(json.dumps({k:sorted(v,key=str) for k,v in d.items()}))
'''
        actual = json.loads(subprocess.check_output(['/usr/bin/python3', '-c', pcb_script, str(pcb)], text=True))
        # The delivered RP1 PCB uses full KiCad hierarchy names and named,
        # single-pad NC nets. Include all native-symbol NC pins, even when
        # the component manifest omits the unused RP2354A pins.
        expected = {ref + '.' + pin: net for net, nodes in new_nets.items() for ref, pin in nodes}
        manifest_expected = {c['ref'] + '.' + str(n): net for c in components for n, net in c['pins'].items()}
        canonical = {k: None if n.startswith('unconnected-') else n.rsplit('/', 1)[-1] for k, n in expected.items()}
        manifest_mismatch = [k for k, net in manifest_expected.items() if canonical.get(k) != net or k not in canonical]
        pad_mismatch = [k for k, net in expected.items() if actual.get(k) != [net]]
        extra_pads = sorted(set(actual) - set(expected))
    erc_violations = [v for sheet in erc['sheets'] for v in sheet['violations']]
    parity = drc.get('schematic_parity', [])
    u2 = next(c for c in components if c['ref'] == 'U2')
    tmc_pins = [{'pin': int(n), 'net': net, 'pcb_net': actual.get('U2.' + n)} for n, net in u2['pins'].items()]
    result = {
        'revision': 'R2-01 RP1 S2 T1',
        'component_count': len(components),
        'connected_net_count': sum(not n.startswith('unconnected-') for n in new_nets),
        'nc_net_count': sum(n.startswith('unconnected-') for n in new_nets),
        'exact_net_names_and_pin_sets_unchanged': old_nets == new_nets,
        'wire_label_junction_nc_geometry': wire_checks,
        'rp1_requirement_fields_retained': retained_fields,
        'rp1_requirement_fields_changed': fw_changed,
        'native_schematic_required_notes_missing': missing_notes,
        'erc_violation_count': len(erc_violations),
        'native_parity_violation_count': len(parity),
        'unconnected_item_count': len(drc['unconnected_items']),
        'all_expected_pcb_pad_nets_checked': len(expected),
        'component_manifest_pin_net_mismatches': manifest_mismatch,
        'pcb_pad_net_mismatches': pad_mismatch,
        'unexpected_numbered_pad_keys': extra_pads,
        'tmc_pin_count': len(tmc_pins),
        'tmc_pin_connections': sorted(tmc_pins, key=lambda p: p['pin']),
        'reviewed_pcb_snapshot_sha256': pcb_snapshot_hash,
        'current_components_sha256': sha(ROOT / 'review/components.json'),
        'native_symbol_library_matches_baseline': sha(ROOT / 'cad/R2_Schematic.kicad_sym') == sha(BASELINE / 'cad/R2_Schematic.kicad_sym'),
        'retained_board_drc_findings': len(drc['violations']),
        'board_drc_scope': 'Reported for context; PCB geometry changes belong to the separate layout task.',
        'firmware_status': 'Requirements only; no firmware source, binary, or bench result was changed or produced.',
    }
    result['pass'] = (len(components) == 84 and result['connected_net_count'] == 59
                      and old_nets == new_nets and all(x['electrical_graphics_unchanged'] for x in wire_checks)
                      and not (fw_changed or missing_notes or erc_violations or parity or drc['unconnected_items'] or manifest_mismatch or pad_mismatch or extra_pads)
                      and len(tmc_pins) == 39 and result['native_symbol_library_matches_baseline'])
    (AUDIT / 'verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ['tmc_pin_connections', 'wire_label_junction_nc_geometry']}, indent=2))
    assert result['pass'], 'T1 circuit verification failed; inspect verification.json'


if __name__ == '__main__':
    main()
