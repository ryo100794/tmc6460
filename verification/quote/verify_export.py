import hashlib
import json
import shutil
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

root = Path('/workspace/scratch/36ac7ea94f55/tmc6460_r2_rp1_s2_t1')
source = root / 'source/drive_0410_updates/TMC6460_R2_01_RP1_S2_cost_and_parts.xlsx'
output = root / 'working/TMC6460_R2_01_RP1_S2_T1_cost_and_parts.xlsx'
review = root / 'working/review/tmc_t1_quote'
ns = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
za = zipfile.ZipFile(source)
zb = zipfile.ZipFile(output)

def xml(z, name):
    return ET.fromstring(z.read(name))

def formula_map(z, part):
    return {c.attrib['r']: c.find('m:f', ns).text
            for c in xml(z, part).findall('m:sheetData/m:row/m:c', ns)
            if c.find('m:f', ns) is not None}

a = xml(za, 'xl/worksheets/sheet1.xml')
b = xml(zb, 'xl/worksheets/sheet1.xml')
result = {
    'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
    'output_sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
    'all_native_formulas_unchanged': all(
        formula_map(za, part) == formula_map(zb, part)
        for part in ['xl/worksheets/sheet1.xml', 'xl/worksheets/sheet2.xml']),
    'native_validation_unchanged': ET.tostring(a.find('m:dataValidations', ns)) == ET.tostring(b.find('m:dataValidations', ns)),
    'conditional_format_unchanged': ET.tostring(a.find('m:conditionalFormatting', ns)) == ET.tostring(b.find('m:conditionalFormatting', ns)),
    'styles_xml_unchanged': za.read('xl/styles.xml') == zb.read('xl/styles.xml'),
    'estimate_row_heights_unchanged_except_68_69': [x.attrib for x in a.findall('m:sheetData/m:row', ns) if x.attrib['r'] not in ['68','69']] == [x.attrib for x in b.findall('m:sheetData/m:row', ns) if x.attrib['r'] not in ['68','69']],
    'row_height_change': 'Rows 68 and 69: 36 to 54 pt to show T1 distances and their uncertainty without clipping.',
    'parts_frozen_panes_unchanged': ET.tostring(xml(za, 'xl/worksheets/sheet2.xml').find('m:sheetViews', ns)) == ET.tostring(xml(zb, 'xl/worksheets/sheet2.xml').find('m:sheetViews', ns)),
    'visual_review': 'Summary, PCB conditions, stencil conditions and parts header rendered and reviewed. No clipped figures or notes.',
    'calculation_engine': 'Artifact Tool. Native Excel application was not run.',
    'price_research_performed': False,
    'uploads_performed': False,
    'orders_placed': False,
}
for key in ['all_native_formulas_unchanged', 'native_validation_unchanged',
            'conditional_format_unchanged', 'styles_xml_unchanged',
            'estimate_row_heights_unchanged_except_68_69', 'parts_frozen_panes_unchanged']:
    assert result[key], key
(review / 'native_export_review.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
sidecar = Path(str(output) + '.inspect.ndjson')
if sidecar.exists():
    sidecar.replace(review / 'final_workbook_inspection.ndjson')
shutil.copyfile('/tmp/tmc_t1_quote_SGvqqj/build.mjs', review / 'build_t1_quote.mjs')
qa_path = review / 'cell_diff_and_qa.json'
qa = json.loads(qa_path.read_text())
qa['native_export_review'] = 'native_export_review.json'
qa['visual_review_complete'] = True
qa['visual_review_ranges'] = ['見積!A1:H29', '見積!A31:H49', '見積!A51:H69', '部品表!A1:K8']
qa_path.write_text(json.dumps(qa, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False, indent=2))
