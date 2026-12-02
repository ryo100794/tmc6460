#!/usr/bin/env python3
"""Generate native hierarchical KiCad 9 schematics from components.json.

Read-only toward PCB generator/PCB. Pin nets come only from the final component
manifest; verified device pin names/types supplement missing NC pins. All
symbols are embedded and also saved to a project-local symbol library.
"""
import argparse
import collections
import hashlib
import json
import math
import re
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NAME = 'TMC6460_R2_01'
Q = lambda value: json.dumps(str(value), ensure_ascii=False)
uid = lambda value: str(uuid.uuid5(uuid.NAMESPACE_URL, 'tmc6460-r2-01/schematic/' + str(value)))
f = lambda n: ('%.4f' % n).rstrip('0').rstrip('.') if n else '0'


def parse_sx(text):
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', text)
    def rec(i):
        if tokens[i] != '(':
            tok = tokens[i]
            return json.loads(tok) if tok.startswith('"') else tok, i + 1
        out = []
        i += 1
        while tokens[i] != ')':
            value, i = rec(i)
            out.append(value)
        return out, i + 1
    return rec(0)[0]


def fields(node, key):
    return [item for item in node if isinstance(item, list) and item and item[0] == key]


def field(node, key, default=None):
    found = fields(node, key)
    return found[0] if found else default


def extract_symbol(text, name):
    start = text.index('(symbol ' + Q(name))
    level, in_str, escape = 0, False, False
    for end in range(start, len(text)):
        c = text[end]
        if in_str:
            if escape:
                escape = False
            elif c == '\\':
                escape = True
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == '(':
            level += 1
        elif c == ')':
            level -= 1
            if level == 0:
                return text[start:end + 1]
    raise ValueError(name)


def fx(size=1.0, justify='', hide=False):
    return '(effects (font (size %s %s))%s%s)' % (
        f(size), f(size), (' (justify ' + justify + ')') if justify else '',
        ' (hide yes)' if hide else '')


def property_(name, value, x, y, size=1.0, hide=False, justify='', angle=0):
    return f'(property {Q(name)} {Q(value)} (at {f(x)} {f(y)} {angle}) {fx(size, justify, hide)})'


class Symbol:
    def __init__(self, key, text, pins, units=None, dimensions=None):
        self.key, self.text, self.pins = key, text, pins
        self.units = units or {1: list(pins)}
        self.dimensions = dimensions or {1: (0, 0)}


def standard_symbol(name, library='Device'):
    text = extract_symbol(Path('/usr/share/kicad/symbols',library+'.kicad_sym').read_text(), name)
    text = text.replace('(symbol ' + Q(name), '(symbol ' + Q('R2_Schematic:' + name), 1)
    tree = parse_sx(text)
    pins = {}
    for sub in fields(tree, 'symbol'):
        for p in fields(sub, 'pin'):
            number = field(p, 'number')[1]
            pos = field(p, 'at')
            pins[number] = dict(x=float(pos[1]), y=float(pos[2]), angle=float(pos[3]),
                                name=field(p, 'name')[1], type=p[1], unit=1)
    return Symbol(name, text, pins)


def block_symbol(key, pin_defs, units=None, width=40.64):
    """pin_defs: number -> (name, ERC type); units: [[left],[right]] per unit."""
    if units is None:
        nums = list(pin_defs)
        cut = (len(nums) + 1) // 2
        units = [(nums[:cut], nums[cut:])]
    all_pins, unit_pins, dimensions = {}, {}, {}
    lib = [f'(symbol {Q("R2_Schematic:"+key)} (pin_names (offset 0.762)) '
           '(exclude_from_sim no) (in_bom yes) (on_board yes)',
           property_('Reference', 'U', 0, 5, hide=True), property_('Value', key, 0, 0, hide=True)]
    for idx, (left, right) in enumerate(units, 1):
        n = max(len(left), len(right), 1)
        half_h = max(5.08, (n + 1) * 1.27)
        dimensions[idx] = (width, 2 * half_h)
        lib.append(f'(symbol {Q(key+"_"+str(idx)+"_1")} '
                   f'(rectangle (start {f(-width/2)} {f(half_h)}) (end {f(width/2)} {f(-half_h)}) '
                   '(stroke (width 0.254) (type default)) (fill (type background)))')
        unit_pins[idx] = []
        for side, nums in [('L', left), ('R', right)]:
            for row, number in enumerate(nums):
                number = str(number)
                y = ((len(nums)-1)/2 - row) * 2.54
                x = (-1 if side == 'L' else 1) * (width/2 + 5.08)
                angle = 0 if side == 'L' else 180
                name, typ = pin_defs[number]
                lib.append(f'(pin {typ} line (at {f(x)} {f(y)} {angle}) (length 5.08) '
                           f'(name {Q(name)} {fx(0.95)}) (number {Q(number)} {fx(0.85)}))')
                all_pins[number] = dict(x=x, y=y, angle=angle, name=name, type=typ, unit=idx)
                unit_pins[idx].append(number)
        lib.append(')')
    lib.append(')')
    return Symbol(key, ''.join(lib), all_pins, unit_pins, dimensions)


def flag_symbol():
    text = '''(symbol "R2_Schematic:PWR_FLAG" (power) (pin_numbers (hide yes))
      (pin_names (offset 0) (hide yes)) (exclude_from_sim no) (in_bom no) (on_board no)
      (property "Reference" "#FLG" (at 0 2.54 0) (effects (font (size 1 1)) (hide yes)))
      (property "Value" "PWR_FLAG" (at 0 5.08 0) (effects (font (size 1 1))))
      (symbol "PWR_FLAG_0_1" (polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.27 2.54) (xy 0 3.81) (xy 1.27 2.54) (xy 0 1.27)) (stroke (width 0) (type default)) (fill (type none))))
      (symbol "PWR_FLAG_1_1" (pin power_out line (at 0 0 90) (length 0)
      (name "pwr" (effects (font (size 1 1)))) (number "1" (effects (font (size 1 1)))))))'''
    return Symbol('PWR_FLAG', text, {'1':dict(x=0, y=0, angle=90, name='pwr', type='power_out', unit=1)})


class Sheet:
    def __init__(self, key, title, page, root_id, cad):
        self.key, self.title, self.page = key, title, page
        self.uuid = uid('sheetfile/' + key)
        self.instance_uuid = uid('sheetinstance/' + key)
        self.root_id, self.cad = root_id, cad
        self.path = '/' + root_id + '/' + self.instance_uuid
        self.items, self.used = [], {}
        self.placed = []
        self.counter = 0
        self.text(title, 15, 16, 2.2)
        self.text('TMC6460 R2-01 RP1 S2 T1 | circuit review | 22 x 32 mm | top assembly; U2 / J2 / J3 hand fitted', 15, 22, 1.05)

    def unique(self, tag):
        self.counter += 1
        return uid(self.key + '/' + tag + '/' + str(self.counter))

    def text(self, text, x, y, size=1.05):
        self.items.append(f'(text {Q(text)} (at {f(x)} {f(y)} 0) {fx(size,"left")} (uuid {self.unique("text")}))')

    def line(self, x1, y1, x2, y2):
        self.items.append(f'(polyline (pts (xy {f(x1)} {f(y1)}) (xy {f(x2)} {f(y2)})) '
                          f'(stroke (width 0.15) (type default)) (uuid {self.unique("line")}))')

    def section(self, title, x, y, width=100):
        self.text(title, x, y, 1.35)
        self.line(x, y+3, x+width, y+3)

    def wire(self, x1, y1, x2, y2):
        self.items.append(f'(wire (pts (xy {f(x1)} {f(y1)}) (xy {f(x2)} {f(y2)})) '
                          f'(stroke (width 0.254) (type default)) (uuid {self.unique("wire")}))')

    def label(self, net, x, y, angle=0, size=0.95):
        # Global labels provide explicit cross-sheet connectivity; no hidden pins.
        self.items.append(f'(global_label {Q(net)} (shape bidirectional) (at {f(x)} {f(y)} {angle}) '
                          f'{fx(size, "left" if angle==0 else "right")} (uuid {self.unique("label")}) '
                          + property_('Intersheetrefs','${INTERSHEET_REFS}',x,y,hide=True) + ')')

    def place(self, c, sym, x, y, angle=0, unit=1, labels=True, extra=None, prop_side=False):
        x,y = round(x/1.27)*1.27,round(y/1.27)*1.27
        ref = c['ref']; self.used[sym.key] = sym
        iid = uid('symbol/' + ref + '/' + str(unit))
        is_flag = ref.startswith('#')
        dnp = c.get('assembly') == 'DNP' or c.get('dnp', False)
        self.placed.append((ref, unit))
        width, height = sym.dimensions.get(unit, (0, 0))
        if prop_side:
            px, py, just = x+3.4, y-1.7, 'left'
        else:
            px, py, just = x, y-height/2-5.3 if height else y-5.0, ''
        if ref.startswith('Y'):
            px,py,just=x-9.0,y-5.0,'right'
        if is_flag:
            px,py,just=x,y-8.0,''
        props = [property_('Reference', ref, px, py, hide=is_flag, justify=just,angle=angle),
                 property_('Value', c.get('value',''), px, py+2.4, 1.0, justify=just,angle=angle),
                 property_('Footprint', c.get('footprint',''),x,y,hide=True),
                 property_('Datasheet', c.get('datasheet',''),x,y,hide=True),
                 property_('MPN',c.get('mpn',''),x,y,hide=True),
                 property_('JLCPCB',c.get('jlc',c.get('lcsc','')),x,y,hide=True),
                 property_('Assembly',c.get('assembly',''),x,y,hide=True),
                 property_('Notes',c.get('notes',''),x,y,hide=True)]
        pins = ''.join(f'(pin {Q(n)} (uuid {uid("pin/"+ref+"/"+str(unit)+"/"+n)}))' for n in sym.units[unit])
        self.items.append(f'(symbol (lib_id {Q("R2_Schematic:"+sym.key)}) (at {f(x)} {f(y)} {angle}) (unit {unit}) '
          f'(exclude_from_sim no) (in_bom {"no" if is_flag or c.get("assembly")=="PCB_ONLY" else "yes"}) '
          f'(on_board {"no" if is_flag else "yes"}) (dnp {"yes" if dnp else "no"}) '
          f'(uuid {iid})'+''.join(props)+pins+
          f'(instances (project {Q(NAME)} (path {Q(self.path)} (reference {Q(ref)}) (unit {unit})))))')
        rad = math.radians(angle)
        for number in sym.units[unit]:
            p = sym.pins[number]
            px = x + p['x']*math.cos(rad)-p['y']*math.sin(rad)
            py = y - p['x']*math.sin(rad)-p['y']*math.cos(rad)
            net = c['pins'].get(number)
            if net is None:
                self.items.append(f'(no_connect (at {f(px)} {f(py)}) (uuid {self.unique("NC")}))')
                continue
            if not labels:
                continue
            orient = math.radians((p['angle']+angle) % 360)
            dx, dy = -math.cos(orient), math.sin(orient)
            ex, ey = px+dx*3.81, py+dy*3.81
            self.wire(px,py,ex,ey)
            if abs(dx) > 0.5:
                self.label(net,ex,ey,0 if dx>0 else 180)
            else:
                # Short horizontal stub keeps vertical passive labels readable.
                xx = ex + (3.81 if dy<0 else -3.81)
                self.wire(ex,ey,xx,ey)
                self.label(net,xx,ey,0 if dy<0 else 180)
        if extra:
            self.text(extra,x,y+height/2+6,0.95)

    def flag(self, num, net, x, y):
        c = {'ref':'#FLG'+str(num),'value':'PWR_FLAG','pins':{'1':net},'assembly':'SCHEMATIC_ONLY'}
        self.place(c, flag_symbol(),x,y)

    def write(self):
        text = f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {self.uuid}) (paper "A3") '
        text += f'(title_block (title {Q(self.title)}) (date "2026-11-30") (rev "RP1 S2 T1") '
        text += '(comment 1 "REVIEW: no fabrication release; see ERC and PCB review reports")) '
        text += '(lib_symbols '+''.join(s.text for s in self.used.values())+')\n'
        text += '\n'.join(self.items) + '\n(embedded_fonts no))\n'
        path = self.cad / (NAME+'_'+self.key+'.kicad_sch')
        path.write_text(text)
        return path


def make_symbols(components):
    syms = {n:standard_symbol(n) for n in ['R','C','L','D_Schottky','D_Zener','D_TVS','LED','Crystal_GND24']}
    syms['Q101'] = standard_symbol('Q_NMOS_GSD','Transistor_FET')
    syms['D304'] = syms['D_TVS']
    rp = json.loads((ROOT/'engineering/rp2354a_pin_definitions.json').read_text())
    pdefs = {str(p['number']):(p['name'],p['type']) for p in rp['pin_map']}
    gpios = [str(p['number']) for p in rp['pin_map'] if p['name'].startswith('GPIO')]
    power = [str(i) for i in [1,6,11,20,23,30,38,39,44,45,46,47,48,49,50,53,54,61]]
    other = [str(i) for i in [21,22,24,25,26,51,52,55,56,57,58,59,60]]
    units = [(gpios[:15],gpios[15:]),(power[:9],power[9:]),(other[:7],other[7:])]
    syms['U1'] = block_symbol('RP2354A',pdefs,units,width=45.72)
    # Exact names, from official TMC6460 data sheet p24.
    nlist = ['CSN','SLEEPN','IREF','VCC_IO','VDD1V8','GND','CLK','UART_TXD','UART_RXD','REF_L','REF_R','PWM_IN','TEMP','ENC_A','ENC_B','ENC_N','HALL_U','HALL_V','HALL_W','VCC_IOF','PGND','OUT3','VS','VS','OUT2','PGND','PGND','OUT1','VS','NC','VCP','CPO','CPI','DRV_EN','FAULTN','SCK','SDI','SDO','EP_GND']
    tdefs = {str(i+1):(n,'passive') for i,n in enumerate(nlist)}
    for n in [1,2,3,7,9,10,11,12,13,34,36,37]: tdefs[str(n)] = (nlist[n-1],'input')
    for n in [14,15,16,17,18,19]: tdefs[str(n)] = (nlist[n-1],'bidirectional')
    for n in [4,6,20,21,23,24,26,27,29,39]: tdefs[str(n)] = (nlist[n-1],'power_in')
    for n in [5,31]: tdefs[str(n)] = (nlist[n-1],'power_out')
    for n in [8,22,25,28,32,33]: tdefs[str(n)] = (nlist[n-1],'output')
    tdefs['35'] = ('FAULTN','open_collector');tdefs['38'] = ('SDO','tri_state');tdefs['30'] = ('NC','no_connect')
    syms['U2'] = block_symbol('TMC6460',tdefs,
        [([str(i) for i in [1,36,37,38,2,34,35,7,8,9,10,11,12,13,14,15,16,17,18,19]],
          [str(i) for i in [4,20,5,6,39,23,24,29,21,26,27,28,25,22,3,31,32,33,30]])],width=40.64)
    defs = {
      'U3':{1:('FB','input'),2:('EN','input'),3:('VIN','power_in'),4:('GND','power_in'),5:('SW','power_out'),6:('BST','passive')},
      'U4':{1:('VIN','power_in'),2:('GND','power_in'),3:('EN','input'),4:('NC','no_connect'),5:('VOUT','power_out')},
      'U5':{1:('RO','output'),2:('nRE','input'),3:('DE','input'),4:('DI','input'),5:('GND','power_in'),6:('A','bidirectional'),7:('B','bidirectional'),8:('VCC','power_in')},
      'U6':{1:('D1','passive'),2:('D2','passive'),3:('GND','passive')},
      'U7':{1:('VCAP','passive'),2:('GND','power_in'),3:('EN','input'),4:('CATHODE','passive'),5:('GATE','output'),6:('ANODE','power_in')},
      'Q301':{1:('D','passive'),2:('D','passive'),3:('G','input'),4:('S','passive'),5:('D','passive'),6:('D','passive')},
      'D401':{1:('IO1/A','passive'),2:('IO2/B','passive'),3:('GND','passive')},
    }
    for ref,p in defs.items():
        syms[ref] = block_symbol(ref+'_DEVICE',{str(n):v for n,v in p.items()},width=25.4)
    for c in components:
        ref = c['ref']
        if ref in syms or ref.startswith(('R','C','L')) or ref in ['D101','D102','D301','D303','Y101']:
            continue
        names = {}
        for p,net in c['pins'].items():
            pname = str(p)
            if ref=='J1':
                pname = {'A1':'GND','A4':'VBUS','A5':'CC1','A6':'D+','A7':'D-','A8':'SBU1','A9':'VBUS','A12':'GND','B1':'GND','B4':'VBUS','B5':'CC2','B6':'D+','B7':'D-','B8':'SBU2','B9':'VBUS','B12':'GND','S1':'SHIELD'}.get(p,p)
            elif ref=='J4':pname={'1':'3V3','2':'GND','3':'ENC_A','4':'HALL_U','5':'ENC_B','6':'HALL_V','7':'ENC_N','8':'HALL_W','MP':'SHIELD'}[p]
            elif ref=='J5':pname={'1':'GND','2':'A','3':'B','MP':'SHIELD'}[p]
            elif ref=='J2':pname={'1':'12V','2':'GND'}[p]
            elif ref=='J3':pname={'1':'U','2':'V','3':'W'}[p]
            names[p] = (pname,'passive')
        syms[ref] = block_symbol(ref+'_CONNECTOR', names, width=15.24 if len(names)<5 else 25.4)
    return syms


# Physically wired functional schematics. All coordinates below use a 2.54 mm grid.
G = 2.54


def functional_symbol(key, definitions, specs):
    out = [f'(symbol {Q("R2_Schematic:"+key)} (pin_names (offset 0.762)) '
           '(exclude_from_sim no) (in_bom yes) (on_board yes)',
           property_('Reference','U',0,5,hide=True),property_('Value',key,0,0,hide=True)]
    pins, units, dims = {}, {}, {}
    for i,(width,height,rows) in enumerate(specs,1):
        dims[i]=(width*G,height*G);units[i]=[]
        out.append(f'(symbol {Q(key+"_"+str(i)+"_1")} (rectangle '
                   f'(start {f(-width*G/2)} {f(height*G/2)}) (end {f(width*G/2)} {f(-height*G/2)}) '
                   '(stroke (width 0.254) (type default)) (fill (type background)))')
        for number,x,y,side in rows:
            number=str(number);name,typ=definitions[number]
            angle={'L':0,'R':180,'T':270,'B':90}[side]
            out.append(f'(pin {typ} line (at {f(x*G)} {f(-y*G)} {angle}) (length 5.08) '
                       f'(name {Q(name)} {fx(1.27)}) (number {Q(number)} {fx(1.27)}))')
            pins[number]=dict(x=x*G,y=-y*G,angle=angle,name=name,type=typ,unit=i)
            units[i].append(number)
        out.append(')')
    out.append(')')
    if set(pins)!=set(definitions):
        raise ValueError((key,'pin coverage',set(definitions)-set(pins),set(pins)-set(definitions)))
    return Symbol(key,''.join(out),pins,units,dims)


def functional_symbols(components):
    syms=make_symbols(components)
    defs={n:(p['name'],p['type']) for n,p in syms['U1'].pins.items()}
    # Every physical RP2354A pin appears exactly once. Power pins are never hidden.
    unused=[2,3,4,5,12,13,14,17,19,27,28,29,31,37,41,42,43]
    host=[(n,-12,-16+2*i,'L') for i,n in enumerate(unused)]
    host += [(n,12,y,'R') for n,y in [(8,-12),(9,-8),(10,-4),(7,0),(35,4),(16,8),(15,12)]]
    power=[(n,-16,-22+4*i,'L') for i,n in enumerate([1,11,20,30,38,45,44,53,54])]
    power += [(49,16,-18,'R'),(46,16,-10,'R'),(48,16,-2,'R'),(50,16,6,'R'),
              (6,16,14,'R'),(23,16,18,'R'),(39,16,22,'R'),(47,-5,28,'B'),(61,5,28,'B')]
    support=[(21,-15,-18,'L'),(22,-15,-10,'L'),(40,-15,4,'L'),(18,-15,16,'L'),
             (24,15,-18,'R'),(25,15,-10,'R'),(26,15,-2,'R'),(60,15,10,'R')]
    support += [(n,15,16+2*i,'R') for i,n in enumerate([55,56,57,58,59])]
    usb=[(52,12,-10,'R'),(51,12,4,'R'),(36,12,18,'R')]
    uart=[(32,12,-8,'R'),(33,12,0,'R'),(34,12,8,'R')]
    syms['U1']=functional_symbol('RP2354A',defs,[(20,36,host),(28,52,power),(26,52,support),(20,42,usb),(20,22,uart)])
    defs={n:(p['name'],p['type']) for n,p in syms['U2'].pins.items()}
    host=[(n,-12,y,'L') for n,y in [(1,-12),(36,-8),(37,-4),(38,0),(2,4),(34,8),(35,12)]]
    host += [(n,12,y,'R') for n,y in [(14,-10),(15,-6),(16,-2),(17,2),(18,6),(19,10)]]
    power=[(8,-15,-25,'L'),(4,-15,-21,'L'),(20,-15,-17,'L'),(5,-15,-11,'L'),(3,-15,-5,'L'),
           (9,-15,3,'L'),(7,-15,7,'L'),(10,-15,11,'L'),(11,-15,15,'L'),(12,-15,19,'L'),(13,-15,23,'L'),(30,-15,27,'L')]
    power += [(28,15,-19,'R'),(25,15,-15,'R'),(22,15,-11,'R'),(23,15,-4,'R'),(24,15,0,'R'),(29,15,4,'R'),
              (31,15,10,'R'),(32,15,16,'R'),(33,15,24,'R')]
    power += [(n,x,30,'B') for n,x in [(6,-8),(21,-4),(26,0),(27,4),(39,8)]]
    syms['U2']=functional_symbol('TMC6460',defs,[(20,32,host),(26,56,power)])
    small={
      'U3':(22,24,[(3,-13,-7,'L'),(2,-13,-1,'L'),(4,0,14,'B'),(6,13,-7,'R'),(5,13,1,'R'),(1,13,9,'R')]),
      'U5':(22,30,[(4,-13,-8,'L'),(1,-13,0,'L'),(2,-13,6,'L'),(3,-13,10,'L'),(8,0,-17,'T'),(5,0,17,'B'),(6,13,-5,'R'),(7,13,5,'R')]),
      'U6':(12,10,[(1,0,-7,'T'),(2,0,7,'B'),(3,8,0,'R')]),
      'U7':(16,18,[(6,-10,-6,'L'),(3,-10,0,'L'),(1,-10,6,'L'),(4,10,-6,'R'),(5,0,-11,'T'),(2,0,11,'B')]),
      'Q301':(16,16,[(4,-10,0,'L'),(3,0,10,'B'),(1,10,-6,'R'),(2,10,-2,'R'),(5,10,2,'R'),(6,10,6,'R')]),
      'D401':(16,14,[(1,-10,-4,'L'),(2,-10,4,'L'),(3,0,9,'B')]),
      'J2':(12,12,[(1,8,-3,'R'),(2,8,3,'R')]),
      'J3':(12,14,[(1,-8,-4,'L'),(2,-8,0,'L'),(3,-8,4,'L')]),
      'J4':(12,32,[(3,-8,-10,'L'),(5,-8,-6,'L'),(7,-8,-2,'L'),(4,-8,2,'L'),(6,-8,6,'L'),(8,-8,10,'L'),(1,0,-18,'T'),(2,-2,18,'B'),('MP',2,18,'B')]),
      'J5':(12,20,[(2,-8,-5,'L'),(3,-8,5,'L'),(1,0,12,'B'),('MP',4,12,'B')]),
      'JBOOT':(8,10,[(1,-6,-3,'L'),(2,-6,3,'L')]),
      'J1':(16,54,[('A8',-10,-21,'L'),('B8',-10,-17,'L'),('A6',-10,-12,'L'),('B6',-10,-10,'L'),('A7',-10,4,'L'),('B7',-10,6,'L'),('A5',-10,16,'L'),('B5',-10,22,'L'),('A4',10,-24,'R'),('A9',10,-20,'R'),('B4',10,-16,'R'),('B9',10,-12,'R'),('A1',10,0,'R'),('A12',10,4,'R'),('B1',10,8,'R'),('B12',10,12,'R'),('S1',10,20,'R')]),
    }
    for ref,(w,h,pins) in small.items():
        defs={n:(p['name'],p['type']) for n,p in syms[ref].pins.items()}
        syms[ref]=functional_symbol(syms[ref].key,defs,[(w,h,pins)])
    for ref in ['TP1','TP2','TP3','TP4']:
        defs={'1':(components[[c['ref'] for c in components].index(ref)]['value'],'passive')}
        syms[ref]=functional_symbol(ref+'_LAND',defs,[(4,3,[(1,-4,0,'L')])])
    return syms


class WiredSheet(Sheet):
    def __init__(self,*args):
        super().__init__(*args)
        self.points={};self.segments=[];self.local_labels=[];self.power_points=[];self.net_label_points=[];self.wire_count=0

    def put(self,c,sym,x,y,angle=0,unit=1,prop=None):
        # Properties stay horizontal even when the passive symbol is rotated.
        xx,yy=x*G,y*G;ref=c['ref'];self.used[sym.key]=sym
        self.placed.append((ref,unit))
        width,height=sym.dimensions.get(unit,(0,0))
        if prop is not None:
            px,py=(x+prop[0])*G,(y+prop[1])*G;just='left'
        elif width:
            px,py=xx,yy-height/2-5.4;just=''
        elif (angle%180==0) != ref.startswith('D'):
            px,py=xx+4.3,yy-1.5;just='left'
        else:
            px,py=xx,yy-7.4;just=''
        if ref.startswith('Y') and prop is None:
            px,py=xx,yy-7.5;just=''
        is_flag=ref.startswith('#');dnp=c.get('assembly')=='DNP'
        prop_angle=angle if angle%180 else 0
        # Keep the manifest Value intact while using a compact visible label
        # where the full description would cross a neighboring conductor.
        display_value={'D304':'5.5 V TVS'}.get(ref)
        props=[property_('Reference',ref,px,py,1.5,hide=is_flag,justify=just,angle=prop_angle),
               property_('Value',c.get('value',''),px,py+3.0,1.27,hide=is_flag or display_value is not None,justify=just,angle=prop_angle),
               property_('Footprint',c.get('footprint',''),xx,yy,hide=True),property_('Datasheet',c.get('datasheet',''),xx,yy,hide=True),
               property_('MPN',c.get('mpn',''),xx,yy,hide=True),property_('JLCPCB',c.get('jlc',c.get('lcsc','')),xx,yy,hide=True),
               property_('Assembly',c.get('assembly',''),xx,yy,hide=True),property_('Notes',c.get('notes',''),xx,yy,hide=True)]
        if display_value is not None:
            props.append(property_('Display_Value',display_value,px,py+3.0,1.27,hide=is_flag,justify=just,angle=prop_angle))
        self.items.append(f'(symbol (lib_id {Q("R2_Schematic:"+sym.key)}) (at {f(xx)} {f(yy)} {angle}) (unit {unit}) '
                          f'(exclude_from_sim no) (in_bom {"no" if is_flag or c.get("assembly")=="PCB_ONLY" else "yes"}) '
                          f'(on_board {"no" if is_flag else "yes"}) (dnp {"yes" if dnp else "no"}) '
                          f'(uuid {uid("symbol/"+ref+"/"+str(unit))})'+''.join(props)+
                          ''.join(f'(pin {Q(n)} (uuid {uid("pin/"+ref+"/"+str(unit)+"/"+n)}))' for n in sym.units[unit])+
                          f'(instances (project {Q(NAME)} (path {Q(self.path)} (reference {Q(ref)}) (unit {unit})))))')
        rad=math.radians(angle)
        result={}
        for n in sym.units[unit]:
            p=sym.pins[n]
            pxy=(round(x+(p['x']*math.cos(rad)-p['y']*math.sin(rad))/G,6),
                 round(y-(p['x']*math.sin(rad)+p['y']*math.cos(rad))/G,6))
            self.points[(ref,n)]=pxy;result[n]=pxy
            if c['pins'].get(n) is None:
                self.items.append(f'(no_connect (at {f(pxy[0]*G)} {f(pxy[1]*G)}) (uuid {self.unique("NC")}))')
        return result

    def P(self,ref,n):return self.points[(ref,str(n))]

    def W(self,net,*points):
        for a,b in zip(points,points[1:]):
            a=tuple(a);b=tuple(b)
            if a==b:continue
            if a[0]!=b[0] and a[1]!=b[1]:raise ValueError(('diagonal',self.key,net,a,b))
            self.wire(a[0]*G,a[1]*G,b[0]*G,b[1]*G)
            self.segments.append((net,a,b));self.wire_count+=1

    def N(self,net,x,y,angle=0):
        self.items.append(f'(label {Q(net)} (at {f(x*G)} {f(y*G)} {angle}) {fx(1.27,"left bottom")} (uuid {self.unique("netlabel")}))')
        self.local_labels.append(net)
        self.net_label_points.append((x,y))

    def PW(self,net,x,y,angle=0):
        self.power_points.append((net,x,y,angle))

    def FLAG(self,num,net,x,y):
        self.put({'ref':'#FLG'+str(num),'value':'PWR_FLAG','pins':{'1':net},'assembly':'SCHEMATIC_ONLY'},flag_symbol(),x,y)

    def note(self,s,x,y,size=1.3):self.text(s,x*G,y*G,size)

    def finish(self):
        # Global power labels are placed off a conductor when their text would
        # otherwise be struck through by that conductor.
        powers=list(self.power_points);self.power_points=[]
        for net,x,y,angle in powers:
            direction=1 if angle==0 else -1
            overlap=any(a[1]==b[1]==y and min(a[0],b[0])<=x<=max(a[0],b[0]) and
                        (max(a[0],b[0])>x if direction==1 else min(a[0],b[0])<x)
                        for n,a,b in self.segments if n==net)
            if overlap:
                target=(x,y-3)
                if any(n!=net and on_segment(target,a,b) for n,a,b in self.segments):target=(x,y+3)
                self.W(net,(x,y),target);x,y=target
            self.label(net,x*G,y*G,angle,1.27);self.power_points.append((net,x,y))
        power={'GND','VM','USB_VBUS','BUCK_VIN','+3V3','+1V1','VREG_AVDD'}
        nets={n for n,a,b in self.segments}
        for net in sorted(nets-power-set(self.local_labels)):
            segs=[(abs(a[0]-b[0]),a,b) for n,a,b in self.segments if n==net and a[1]==b[1]]
            if segs:
                _,a,b=max(segs);x=min(a[0],b[0])+1;y=a[1]
            else:
                _,a,b=next(v for v in self.segments if v[0]==net);x=a[0];y=min(a[1],b[1])
            self.N(net,x,y)
        # Junction dots only where a branch of the same electrical net meets.
        candidates={p for n,a,b in self.segments for p in (a,b)}
        candidates |= {p for p in self.points.values()}
        candidates |= {(x,y) for n,x,y in self.power_points}
        candidates |= set(self.net_label_points)
        for pt in candidates:
            pernet={}
            for net,a,b in self.segments:
                if on_segment(pt,a,b):
                    directions=pernet.setdefault(net,set())
                    if a[0]==b[0]:
                        if min(a[1],b[1])<pt[1]:directions.add('N')
                        if max(a[1],b[1])>pt[1]:directions.add('S')
                    else:
                        if min(a[0],b[0])<pt[0]:directions.add('W')
                        if max(a[0],b[0])>pt[0]:directions.add('E')
            if len(pernet)>1:
                raise ValueError(('unintended junction',self.key,pt,pernet))
            if any(len(d)>2 for d in pernet.values()):
                self.items.append(f'(junction (at {f(pt[0]*G)} {f(pt[1]*G)}) (diameter 0.9) (color 0 0 0 0) (uuid {self.unique("junction")}))')
        # Native KiCad connectivity requires branches to end at explicit wire
        # endpoints. Split every conductor at connected pin/junction positions.
        normalized=set()
        for net,a,b in self.segments:
            cuts=sorted({p for p in candidates if on_segment(p,a,b)})
            for p,q in zip(cuts,cuts[1:]):
                if p!=q:normalized.add((net,p,q))
        self.items=[v for v in self.items if not v.startswith('(wire ')]
        self.segments=sorted(normalized)
        for net,a,b in self.segments:self.wire(a[0]*G,a[1]*G,b[0]*G,b[1]*G)
        self.wire_count=len(self.segments)


def on_segment(p,a,b):
    return (a[0]==b[0]==p[0] and min(a[1],b[1])<=p[1]<=max(a[1],b[1])) or (a[1]==b[1]==p[1] and min(a[0],b[0])<=p[0]<=max(a[0],b[0]))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--components',type=Path,default=ROOT/'review/components.json')
    parser.add_argument('--cad-dir',type=Path,default=ROOT/'cad');parser.add_argument('--no-export',action='store_true');args=parser.parse_args()
    cs=json.loads(args.components.read_text());byref={c['ref']:c for c in cs};syms=functional_symbols(cs)
    cad=args.cad_dir;review=cad.parent/'review';pdf_dir=cad.parent/'pdf'
    for d in [cad,review,pdf_dir]:d.mkdir(exist_ok=True,parents=True)
    baseline={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [cad/(NAME+'.kicad_pcb'),cad/(NAME+'.kicad_pro'),args.components] if p.exists()}
    root_id=uid('root')
    specs=[('Power','Power input and 3.3 V buck'),('Motor_Power','TMC6460 power stage and motor'),('Host_Feedback','RP2354A to TMC6460 / encoder'),
           ('MCU_Power','RP2354A supplies and internal regulator'),('Clock_Debug','RP2354A clock / boot / debug / analog'),('USB','USB-C interface'),('RS485','RS-485 interface')]
    sheets={k:WiredSheet(k,t,i+2,root_id,cad) for i,(k,t) in enumerate(specs)}
    placed=set()
    def put(s,ref,x,y,angle=None,unit=1,prop=None):
        c=byref[ref];sym=syms.get(ref)
        if sym is None:
            key='R' if ref.startswith('R') else 'C' if ref.startswith('C') else 'L' if ref.startswith('L') else 'Crystal_GND24' if ref.startswith('Y') else 'LED' if ref=='D101' else 'D_Zener' if ref=='D301' else 'D_Schottky'
            sym=syms[key]
        if angle is None:angle=0
        placed.add(ref);return s.put(c,sym,x,y,angle,unit,prop)

    # VM Schottky OR, USB ideal diode and VBUS TVS, followed by the buck regulator.
    # Q301's exposed drain/source lands repeat pad numbers 1/4 in the footprint.
    # Only its six electrical pin numbers belong in the schematic.
    s=sheets['Power'];put(s,'J2',20,20);put(s,'D303',44,17,180);put(s,'D301',33,30,270,prop=(11,-1))
    put(s,'U3',84,36);put(s,'C301',56,24,prop=(-9,0));put(s,'C304',109,30);put(s,'L301',119,37,90)
    put(s,'C302',133,49);put(s,'C303',151,49);put(s,'R301',119,57);put(s,'R302',119,72);put(s,'C307',138,57)
    put(s,'Q301',46,51,prop=(0,-12));put(s,'U7',44,76,prop=(12,10))
    put(s,'D304',10,62,270,prop=(6,0));put(s,'C308',24,62);put(s,'C309',10,87)
    s.W('VM',s.P('J2',1),(33,17),s.P('D303',2));s.W('VM',(33,17),s.P('D301',1));s.PW('VM',33,17,180);s.FLAG(1,'VM',33,17)
    s.W('GND',s.P('J2',2),(28,39),(33,39),s.P('D301',2));s.PW('GND',28,39,180)
    s.W('BUCK_VIN',s.P('D303',1),(66,17),(66,29),s.P('U3',3))
    s.W('BUCK_VIN',s.P('U3',2),(66,35),(66,29));s.W('BUCK_VIN',(56,17),s.P('C301',1));s.W('GND',s.P('C301',2),(56,35));s.PW('GND',56,35)
    s.PW('BUCK_VIN',66,17);s.FLAG(4,'BUCK_VIN',66,17)
    s.W('USB_VBUS',(10,51),s.P('Q301',4));s.PW('USB_VBUS',10,51,180);s.FLAG(3,'USB_VBUS',10,51)
    for ref in ['D304','C308']:
        x=s.P(ref,1)[0];s.W('USB_VBUS',(x,51),s.P(ref,1));s.W('GND',s.P(ref,2),(x,69));s.PW('GND',x,69)
    s.W('USB_VBUS',(18,51),(18,92),(10,92),s.P('C309',2))
    for n in [6,3]:s.W('USB_VBUS',(18,s.P('U7',n)[1]),s.P('U7',n))
    s.W('USB_IDEAL_VCAP',s.P('U7',1),(10,82),s.P('C309',1))
    s.W('USB_IDEAL_GATE',s.P('U7',5),(44,61),s.P('Q301',3));s.N('USB_IDEAL_GATE',44,63)
    for n in [1,2,5,6]:s.W('BUCK_VIN',s.P('Q301',n),(58,s.P('Q301',n)[1]))
    s.W('BUCK_VIN',(58,45),(58,57));s.W('BUCK_VIN',(58,51),(62,51),(62,17))
    s.W('BUCK_VIN',s.P('U7',4),(62,70),(62,51));s.W('GND',s.P('U7',2),(44,92));s.PW('GND',44,92)
    s.W('GND',(84,80),(151,80));s.PW('GND',84,80,180);s.FLAG(2,'GND',84,80)
    s.W('GND',s.P('U3',4),(84,80));s.W('BUCK_BST',s.P('U3',6),(109,29),s.P('C304',1))
    s.W('BUCK_SW',s.P('U3',5),(109,37),s.P('L301',1));s.W('BUCK_SW',s.P('C304',2),(109,37))
    s.W('+3V3',s.P('L301',2),(151,37));s.PW('+3V3',151,37);s.FLAG(5,'+3V3',151,37)
    for ref in ['C302','C303']:
        x=s.P(ref,1)[0];s.W('+3V3',(x,37),s.P(ref,1));s.W('GND',s.P(ref,2),(x,80))
    s.W('+3V3',(125,37),(125,51),(119,51),s.P('R301',1));s.W('+3V3',(125,51),(138,51),s.P('C307',1))
    s.W('BUCK_FB',s.P('R301',2),(119,64),s.P('R302',1));s.W('BUCK_FB',(119,64),(138,64),s.P('C307',2))
    s.W('BUCK_FB',s.P('U3',1),(104,45),(104,64),(119,64));s.W('GND',s.P('R302',2),(119,80))
    s.note('J2: nominal 12 V. D303 isolates VM from USB. U7 / Q301 replace the former USB Schottky diode.',10,97)
    s.note('C309 connects VCAP to ANODE; minimum effective 100 nF. Q301 exposed lands are D / S, never GND.',10,101)
    s.note('R301 / R302 = 196 kohm / 62 kohm; nominal 3.329 V. USB-only logic budget: 0.45 A at +3V3.',10,105)
    s.note('D304 protects VBUS at J1. D301 is not a brake load. VM has no reverse-polarity protection.',10,109)

    # TMC6460 power unit, direct motor wiring, all charge-pump pins and local bypassing.
    s=sheets['Motor_Power'];put(s,'U2',77,41,unit=2);put(s,'J3',139,26)
    for ref,x,y in [('C201',22,23),('C203',36,23),('C202',22,40),('R201',42,44),('C208',126,54),('C209',143,61),('C204',33,84),('C205',64,84),('C206',100,84),('C207',134,84)]:put(s,ref,x,y,prop=(2,-3) if ref=='R201' else None)
    s.W('+3V3',(18,16),(48,16),(48,24));s.PW('+3V3',18,16,180)
    for n in [4,20]:s.W('+3V3',s.P('U2',n),(48,s.P('U2',n)[1]))
    for ref in ['C201','C203']:
        x=s.P(ref,1)[0];s.W('+3V3',(x,16),s.P(ref,1));s.W('GND',s.P(ref,2),(x,29))
    s.W('GND',(22,29),(36,29));s.PW('GND',22,29,180)
    s.W('TMC_1V8',s.P('U2',5),(22,30),s.P('C202',1));s.W('IREF',s.P('U2',3),(42,36),s.P('R201',1))
    for ref in ['C202','R201']:s.W('GND',s.P(ref,2),(s.P(ref,2)[0],50))
    s.W('GND',(22,50),(42,50));s.PW('GND',22,50,180)
    s.W('+3V3',s.P('U2',9),(54,44));s.PW('+3V3',54,44,180)
    for n in [7,10,11,12,13]:s.W('GND',s.P('U2',n),(58,s.P('U2',n)[1]))
    s.W('GND',(58,48),(58,74),(85,74))
    for n in [6,21,26,27,39]:s.W('GND',s.P('U2',n),(s.P('U2',n)[0],74))
    s.PW('GND',58,74,180)
    for n,j in [(28,1),(25,2),(22,3)]:s.W(byref['U2']['pins'][str(n)],s.P('U2',n),s.P('J3',j))
    for n in [23,24,29]:s.W('VM',s.P('U2',n),(104,s.P('U2',n)[1]))
    s.W('VM',(104,35),(104,77));s.PW('VM',104,35)
    s.W('VCP',s.P('U2',31),(126,51),s.P('C208',1));s.W('VM',s.P('C208',2),(126,63),(104,63))
    s.W('CPO',s.P('U2',32),(143,57),s.P('C209',1));s.W('CPI',s.P('U2',33),(143,65),s.P('C209',2))
    s.W('VM',(33,77),(134,77));s.W('GND',(33,91),(134,91));s.PW('GND',33,91,180)
    for ref in ['C204','C205','C206','C207']:
        x=s.P(ref,1)[0];s.W('VM',(x,77),s.P(ref,1));s.W('GND',s.P(ref,2),(x,91))
    s.note('U2A on sheet 4 and U2B above share one package. EP39, logic GND and power GND connect to GND.',10,93)
    s.note('C208: VCP to VM, 1 uF. C209: CPO to CPI, 47 nF. U2 and J3 are hand fitted.',10,96)
    s.note('R201: set MCC_CONFIG.GDRV.USE_INTERNAL_R_REF = 0, then reset the I/O Controller to reinitialize the ADC.',10,99)
    s.note('CLK is tied low: internal clock only. REF_R is tied low: never remap it to BRAKE or DIRECT_OUT.',10,102)
    s.note('TEMP is tied low: no external motor-temperature measurement. U2 pin 30 and UART_TXD are NC.',10,105)
    s.note('Requirements only; firmware is not implemented. ADI TMC6460 Rev.0 pp.22-24, 29, 54, 156.',10,108)

    # Host SPI and control lines connect MCU pins to driver pins with uninterrupted wires.
    s=sheets['Host_Feedback'];put(s,'U1',28,42,unit=1);put(s,'U2',86,42,unit=1);put(s,'J4',140,42,prop=(-10,-19))
    for n,m in [(8,1),(9,36),(10,37),(7,38),(35,2),(16,34),(15,35)]:s.W(byref['U1']['pins'][str(n)],s.P('U1',n),s.P('U2',m))
    for ref,x,node in [('R202',48,30),('R203',56,46),('R205',64,54)]:
        put(s,ref,x,20);s.W('+3V3',(x,16),s.P(ref,1));s.W(byref[ref]['pins']['2'],s.P(ref,2),(x,node))
    s.W('+3V3',(48,16),(64,16));s.PW('+3V3',48,16,180)
    put(s,'R204',57,66);s.W('TMC_EN',(57,50),s.P('R204',1));s.W('GND',s.P('R204',2),(57,72));s.PW('GND',57,72)
    for n,m in [(14,3),(15,5),(16,7),(17,4),(18,6),(19,8)]:s.W(byref['U2']['pins'][str(n)],s.P('U2',n),s.P('J4',m))
    s.W('+3V3',s.P('J4',1),(140,20));s.PW('+3V3',140,20)
    s.W('GND',s.P('J4',2),(138,66),(142,66),s.P('J4','MP'));s.PW('GND',138,66,180)
    s.note('SPI0: GPIO5 CSn, GPIO6 SCK, GPIO7 SDI (MOSI), GPIO4 SDO (MISO). Use SPI mode 1, <= 8 MHz.',10,84)
    s.note('GPIO23: SLEEPN; GPIO12: DRV_EN; GPIO11: FAULTN. Keep DRV_EN low during reset and all startup checks.',10,87)
    s.note('After +3V3 / ADC_AVDD are valid, wait >= 20 ms. Require +3V3 >= 3.15 V and qualified VM 10.8-13.2 V.',10,90)
    s.note('Read SYS_READY_STATE; configure RREF / ADC and FAULTN mask; verify configuration before enabling DRV_EN.',10,93)
    s.note('FAULTN mask resets to 0: configure fault / event bits. Never assert SLEEPN while the motor is moving.',10,96)
    s.note('J4: 3.3 V push-pull feedback, powered by this board with common GND. No external pull-ups or level shifters.',10,99)
    s.note('No 5 V feedback and no input drive while +3V3 is off. Set ABN / Hall mode to match the sensor.',10,102)
    s.note('U1A / U2A are the same packages used elsewhere. J4 signals connect directly to U2. Unused GPIOs are NC.',10,105)
    s.note('Requirements only; see review/firmware_requirements.json. ADI TMC6460 Rev.0 pp.15-24, 29-32, 46.',10,108)

    # All supply pins, the actual internal switcher loop, and the two decoupling banks.
    s=sheets['MCU_Power'];put(s,'U1',57,42,unit=2)
    for ref,x,y,a in [('L101',101,40,270),('R104',120,20,270),('C101',146,17,0),('C102',126,47,0),('C103',102,27,0)]:put(s,ref,x,y,a)
    s.W('+3V3',(34,16),(34,52));s.PW('+3V3',34,16,180)
    for n in [1,11,20,30,38,45,44,53,54]:s.W('+3V3',s.P('U1',n),(34,s.P('U1',n)[1]))
    s.W('+3V3',s.P('U1',49),(76,24),(76,12),(146,12));s.W('+3V3',(146,12),s.P('C101',1))
    s.W('GND',s.P('C101',2),(146,24));s.PW('GND',146,24)
    s.W('+3V3',s.P('R104',1),(140,20),(140,12));s.PW('+3V3',140,12)
    s.W('VREG_AVDD',s.P('U1',46),(80,32),(80,20),s.P('R104',2));s.W('VREG_AVDD',(102,20),s.P('C103',1))
    s.W('GND',s.P('C103',2),(102,34));s.PW('GND',102,34);s.PW('VREG_AVDD',102,20);s.FLAG(7,'VREG_AVDD',102,17)
    s.W('VREG_LX',s.P('U1',48),s.P('L101',2));s.W('+1V1',s.P('L101',1),(112,40),(126,40),s.P('C102',1))
    s.W('GND',s.P('C102',2),(126,54));s.PW('GND',126,54)
    s.W('+1V1',s.P('U1',50),(112,48),(112,40));s.PW('+1V1',112,40);s.FLAG(6,'+1V1',112,40)
    s.W('+1V1',(112,48),(112,56),(83,56),(83,64))
    for n in [6,23,39]:s.W('+1V1',s.P('U1',n),(83,s.P('U1',n)[1]))
    s.W('GND',s.P('U1',47),(52,75),(62,75),s.P('U1',61));s.PW('GND',52,75,180)
    s.W('+1V1',(83,61),(146,61));s.W('GND',(100,77),(146,77));s.PW('GND',100,77,180)
    for ref,x in [('C110',100),('C111',123),('C112',146)]:
        put(s,ref,x,70);s.W('+1V1',(x,61),s.P(ref,1));s.W('GND',s.P(ref,2),(x,77))
    s.W('+3V3',(22,82),(142,82));s.PW('+3V3',22,82,180);s.W('GND',(22,94),(142,94));s.PW('GND',22,94,180)
    for i,ref in enumerate(['C113','C114','C115','C116','C117','C118','C119']):
        x=22+20*i;put(s,ref,x,88);s.W('+3V3',(x,82),s.P(ref,1));s.W('GND',s.P(ref,2),(x,94))
    s.note('U1B is the RP2354A supply unit. C111 is 4.7 uF and must connect locally to DVDD pin 23.',10,101)
    s.note('L101 returns VREG_LX to +1V1; VREG_FB senses +1V1. R104 / C103 filter VREG_AVDD. Keep copper out below LX.',10,106)

    # Clock, boot, rear debug lands, isolated VM ADC divider and status indicator.
    s=sheets['Clock_Debug'];put(s,'U1',78,42,unit=3);put(s,'Y101',33,28,prop=(4,-5));put(s,'R103',50,32,270)
    put(s,'C104',24,36);put(s,'C105',42,38)
    s.W('XIN',s.P('U1',21),(60,24),(60,20),(24,20),(24,28),s.P('Y101',1));s.W('XIN',(24,28),s.P('C104',1))
    s.W('XOUT',s.P('U1',22),s.P('R103',1));s.W('XTAL_OUT',s.P('R103',2),(42,32),(42,28),s.P('Y101',3));s.W('XTAL_OUT',(42,32),s.P('C105',1))
    s.W('GND',s.P('Y101',2),(33,23));s.PW('GND',33,23)
    s.W('GND',s.P('Y101',4),(33,44));s.W('GND',s.P('C104',2),(24,44),(42,44),s.P('C105',2));s.PW('GND',24,44,180)
    for ref,x,y in [('R120',22,54),('R121',40,77),('C120',22,77),('R122',53,80),('R106',112,18),('R107',103,18)]:put(s,ref,x,y)
    put(s,'Q101',36,64,90,prop=(6,-6));put(s,'D102',48,86,270,prop=(-11,-1))
    put(s,'D101',53,89,90,prop=(9,-1));put(s,'R105',117,52,90);put(s,'JBOOT',142,55)
    s.N('LED_A',53,85)
    s.W('VM',(22,48),s.P('R120',1));s.PW('VM',22,48,180)
    s.W('VM_SENSE_RAW',s.P('R120',2),(22,63),s.P('Q101',3));s.W('VM_SENSE_RAW',(22,63),s.P('C120',1))
    s.W('+3V3',s.P('Q101',1),(36,70));s.PW('+3V3',36,70,180)
    s.W('VM_SENSE',s.P('Q101',2),(48,63),(48,46),s.P('U1',40))
    s.W('VM_SENSE',(40,63),s.P('R121',1));s.W('VM_SENSE',(48,63),s.P('D102',1))
    for ref in ['R121','C120','D102']:s.W('GND',s.P(ref,2),(s.P(ref,2)[0],94))
    s.W('GND',(22,94),(48,94));s.PW('GND',22,94,180)
    s.W('STATUS_LED',s.P('U1',18),(54,58),(54,77),(53,77),s.P('R122',1));s.W('LED_A',s.P('R122',2),s.P('D101',2));s.W('GND',s.P('D101',1),(53,96));s.PW('GND',53,96)
    for ref,y,n in [('TP1',24,24),('TP2',32,25),('TP4',40,26)]:
        put(s,ref,131,y);s.W(byref[ref]['pins']['1'],s.P('U1',n),s.P(ref,1))
    put(s,'TP3',131,48);s.W('GND',s.P('TP3',1),(120,48));s.PW('GND',120,48,180)
    s.W('+3V3',(103,13),(112,13));s.PW('+3V3',103,13,180)
    for ref in ['R106','R107']:s.W('+3V3',(s.P(ref,1)[0],13),s.P(ref,1))
    s.W('RUN',s.P('R106',2),(112,40));s.W('RP_QSPI_CSN',s.P('U1',60),s.P('R105',1));s.W('RP_QSPI_CSN',s.P('R107',2),(103,52))
    s.W('BOOTSEL_PAD',s.P('R105',2),s.P('JBOOT',1));s.W('GND',s.P('JBOOT',2),(128,58));s.PW('GND',128,58,180)
    s.note('VM sense: 220 kohm / 10 kohm, nominal VM/23. Q101 gate is +3V3; C120 stays on the raw drain side.',10,97)
    s.note('Wait 20 ms after +3V3 stabilizes; ADC GPIO26 requires IE / pulls / output disabled. See power-transition limits.',10,101)
    s.note('TP1 / TP2 / TP3 / TP4: rear SWCLK / SWDIO / GND / RUN lands. JBOOT is a top-side shorting pad.',10,105)
    s.note('Hold BOOTSEL_PAD low while releasing RUN to select ROM boot. D102 clamps negative ADC transients to GND.',10,109)

    # USB D+/D- are continuous lines. The ESD array is a shunt on those lines.
    s=sheets['USB'];put(s,'U1',25,40,unit=4);put(s,'J1',135,40,prop=(-8,-34));put(s,'U6',86,37,prop=(-7,-14))
    put(s,'R101',55,30,90);put(s,'R102',55,44,90);put(s,'R108',110,65);put(s,'R109',116,72)
    put(s,'R112',65,64);put(s,'R113',65,78)
    s.W('RP_USB_DP',s.P('U1',52),s.P('R101',1));s.W('RP_USB_DM',s.P('U1',51),s.P('R102',1))
    s.W('USB_DP',s.P('R101',2),s.P('U6',1),(120,30),(120,28),s.P('J1','A6'));s.W('USB_DP',(120,30),s.P('J1','B6'))
    s.W('USB_DM',s.P('R102',2),s.P('U6',2),(120,44),s.P('J1','A7'));s.W('USB_DM',(120,44),(120,46),s.P('J1','B7'))
    # TPD2EUSB30A has three pins only: 1 D+, 2 D-, 3 GND.
    # Both I/O pins are explicit shunt junctions on continuous data lines.
    s.W('USB_VBUS',(150,10),(150,28));
    for n in ['A4','A9','B4','B9']:s.W('USB_VBUS',s.P('J1',n),(150,s.P('J1',n)[1]))
    s.W('USB_VBUS',(150,10),(65,10),(65,62.5));s.PW('USB_VBUS',150,16);s.W('USB_VBUS',(65,62.5),s.P('R112',1))
    s.W('GND',s.P('U6',3),(99,37),(99,87));s.W('GND',(65,87),(150,87));s.PW('GND',65,87,180)
    for n in ['A1','A12','B1','B12','S1']:s.W('GND',s.P('J1',n),(150,s.P('J1',n)[1]))
    s.W('GND',(150,40),(150,87))
    s.W('USB_CC1',s.P('J1','A5'),(110,56),s.P('R108',1));s.W('USB_CC2',s.P('J1','B5'),(116,62),s.P('R109',1))
    for ref in ['R108','R109','R113']:s.W('GND',s.P(ref,2),(s.P(ref,2)[0],87))
    s.W('USB_VBUS_SENSE',s.P('R112',2),(65,71),s.P('R113',1));s.W('USB_VBUS_SENSE',(65,71),(44,71),(44,58),s.P('U1',36))
    s.note('D+ and D- connect through R101 / R102. U6 TPD2EUSB30A shunts data lines to GND; no VBUS pin.',10,96)
    s.note('J1 is the side USB-C receptacle. Each CC pin has its own 5.1 kohm pull-down. SBU1 / SBU2 are NC.',10,101)
    s.note('USB_VBUS feeds U7 / Q301 and dedicated VBUS TVS D304 on sheet 2. R112 / R113 sense VBUS on GPIO24.',10,106)

    # RS-485 transceiver, tied enable pins, transient clamp and selectable termination.
    s=sheets['RS485'];put(s,'U1',25,40,unit=5);put(s,'U5',75,40,prop=(-9,-17));put(s,'J5',143,40)
    put(s,'C401',95,21);put(s,'R401',52,62);put(s,'D401',117,66);put(s,'R402',136,64);put(s,'R403',136,79)
    s.W('RS485_TX',s.P('U1',32),s.P('U5',4));s.W('RS485_RX',s.P('U1',33),s.P('U5',1))
    s.W('RS485_DE',s.P('U1',34),(57,48),(57,46),s.P('U5',2));s.W('RS485_DE',(57,48),(57,50),s.P('U5',3));s.W('RS485_DE',(52,48),s.P('R401',1))
    s.W('GND',s.P('R401',2),(52,90),(147,90));s.PW('GND',52,90,180)
    s.W('+3V3',s.P('U5',8),(75,16),(95,16),s.P('C401',1));s.PW('+3V3',75,16,180)
    s.W('GND',s.P('C401',2),(95,27));s.PW('GND',95,27)
    s.W('GND',s.P('U5',5),(75,90))
    s.W('RS485_A',s.P('U5',6),s.P('J5',2));s.W('RS485_B',s.P('U5',7),s.P('J5',3))
    s.W('RS485_A',(101,35),(101,62),s.P('D401',1));s.W('RS485_B',(104,45),(104,70),s.P('D401',2))
    s.W('GND',s.P('D401',3),(117,90));s.W('GND',s.P('J5',1),(143,90));s.W('GND',s.P('J5','MP'),(147,90))
    s.W('RS485_A',(130,35),(130,60),(136,60),s.P('R402',1));s.W('TERM_LINK',s.P('R402',2),s.P('R403',1));s.W('RS485_B',s.P('R403',2),(136,84),(128,84),(128,45))
    s.N('TERM_LINK',136,73)
    s.note('UART1 uses GPIO20 TX and GPIO21 RX. GPIO22 drives nRE and DE together.',10,98)
    s.note('R403 is DNP. Populate R403 only at a physical bus end; R402 + R403 then provide the 120 ohm termination.',10,103)
    s.note('J5: 1 GND, 2 A (noninverting), 3 B (inverting). No galvanic isolation.',10,108)

    if set(byref)!=placed:raise RuntimeError(('unplaced',set(byref)-placed))
    for s in sheets.values():s.finish();s.write()
    # Remove obsolete generated child sheets, leaving no misleading former pinout pages.
    for suffix in ['Driver_Encoder','MCU_USB_RS485','USB_RS485']:
        (cad/(NAME+'_'+suffix+'.kicad_sch')).unlink(missing_ok=True)
    top=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {root_id}) (paper "A3") '
         '(title_block (title "TMC6460 R2-01 RP1 S2 T1: connected circuit schematics") (date "2026-11-30") (rev "RP1 S2 T1")) (lib_symbols)']
    def tx(t,x,y,size=1.3):top.append(f'(text {Q(t)} (at {f(x*G)} {f(y*G)} 0) {fx(size,"left")} (uuid {uid("toptext/"+t)}))')
    tx('TMC6460 + RP2354A',8,8,3);tx('Connected circuit schematics | R2-01 RP1 S2 T1 | 22 x 32 mm | side USB-C | four rear SWD lands',8,14,1.5)
    tx('SHEET INDEX - open a sheet to follow the actual component-to-component wiring',8,19,1.5)
    descriptions=[('VM Schottky OR and USB ideal diode feed AP63200 and L301.','U7 / Q301 provide reverse blocking; D304 protects USB VBUS.'),
                  ('U2B, motor terminal J3, bypass capacitors, IREF and charge pump.','U2A on sheet 4 is the same TMC6460 package.'),
                  ('U1A is wired directly to U2A. U2A is wired directly to J4.','SPI, enable, sleep, fault, ABN and Hall connections are drawn.'),
                  ('U1B supply pins, 1.1 V switcher loop and all decoupling capacitors.','C111 is 4.7 uF at DVDD pin 23; every supply pin is explicit.'),
                  ('U1C, crystal, boot resistor network, SWD lands, ADC and LED.','Q101 isolates VM sense; C120 is on its raw drain side.'),
                  ('U1D, USB series resistors, 3-pin ESD array and USB-C receptacle.','U6 pins 1 / 2 / 3 are D+ / D- / GND. CC and VBUS sense are shown.'),
                  ('U1E, SP3485, bus protection, optional termination and J5.','R403 is DNP. TX / RX / nRE / DE connections are drawn.')]
    summaries=['J2 / D303-D304 / U7 / Q301 / U3 / L301', 'U2B / J3 / R201 / C201-C209', 'U1A / U2A / J4 / R202-R205',
               'U1B / L101 / R104 / C101-C119', 'U1C / Y101 / Q101 / D102 / TP1-TP4', 'U1D / J1 / U6 / R101-R113', 'U1E / U5 / D401 / J5 / R401-R403']
    for i,(key,title) in enumerate(specs):
        sh=sheets[key];x,y=10,24+i*10.5
        top.append(f'(sheet (at {f(x*G)} {f(y*G)}) (size 116.84 17.78) (fields_autoplaced yes) '
                   f'(stroke (width 0.254) (type default)) (fill (color 0 0 0 0)) (uuid {sh.instance_uuid}) '
                   +property_('Sheetname',str(i+2)+'  '+title,x*G,(y-1.2)*G,1.5,justify='left')
                   +property_('Sheetfile',NAME+'_'+key+'.kicad_sch',x*G,(y+8)*G,.7,hide=True)
                   +f'(instances (project {Q(NAME)} (path {Q("/"+root_id)} (page {Q(str(i+2))})))))')
        tx(summaries[i],x+2,y+3.5,1.5)
        tx(descriptions[i][0],60,y+2,1.4);tx(descriptions[i][1],60,y+5,1.3)
    tx('Wire junctions use filled dots. Crossing wires without a dot are not connected.',10,101,1.5)
    tx('The eight sheets describe the R2-01 RP1 S2 T1 engineering review design. No fabrication release.',10,105,1.3)
    top.append('(sheet_instances (path "/" (page "1"))) (embedded_fonts no))')
    main_path=cad/(NAME+'.kicad_sch');main_path.write_text('\n'.join(top)+'\n')
    alls={s.key:s for sh in sheets.values() for s in sh.used.values()}
    (cad/'R2_Schematic.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")\n'+''.join(s.text.replace(Q('R2_Schematic:'+s.key),Q(s.key),1)+'\n' for s in alls.values())+')\n')
    (cad/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "R2_Schematic") (type "KiCad") (uri "${KIPRJMOD}/R2_Schematic.kicad_sym") (options "") (descr "Functionally grouped verified pins; explicit physical wires")))\n')
    manifest={'source_sha256':hashlib.sha256(args.components.read_bytes()).hexdigest(),'components':len(cs),'instances':sum(len(s.placed) for s in sheets.values()),'page_count':8,
              'wire_segments':sum(s.wire_count for s in sheets.values()),'files':[str(main_path)]+[str(cad/(NAME+'_'+k+'.kicad_sch')) for k,t in specs],
              'sheet_wire_segments':{k:s.wire_count for k,s in sheets.items()},'presentation':'Functional multi-unit devices; component pins joined by real schematic wires. Local labels name drawn nets; only common supplies cross sheets.'}
    (review/'schematic_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    if args.no_export:print(json.dumps(manifest,indent=2));return
    def run(cmd):
        r=subprocess.run(cmd,capture_output=True,text=True)
        if r.returncode:raise RuntimeError(' '.join(cmd)+'\n'+r.stdout+'\n'+r.stderr)
        return r
    with tempfile.TemporaryDirectory(prefix='tmc6460_wired_schematic_') as tmpdir:
        tmp=Path(tmpdir)
        for item in cad.iterdir():
            if item.suffix in ['.kicad_sch','.kicad_sym','.kicad_pro'] or item.name in ['sym-lib-table','fp-lib-table']:shutil.copy2(item,tmp/item.name)
            elif item.is_dir() and item.suffix=='.pretty':(tmp/item.name).symlink_to(item.resolve(),target_is_directory=True)
        source=tmp/main_path.name;netpath=review/'schematic.net.xml'
        run(['kicad-cli','sch','export','netlist','--format','kicadxml','--output',str(netpath),str(source)])
        result=compare_connected_netlist(cs,netpath,syms)
        (review/'schematic_netlist_check.json').write_text(json.dumps(result,indent=2)+'\n')
        if not result['pass']:raise RuntimeError('Netlist mismatch: '+json.dumps(result))
        run(['kicad-cli','sch','export','pdf','--output',str(pdf_dir/(NAME+'_schematic.pdf')),'--exclude-pdf-property-popups','--black-and-white','--no-background-color',str(source)])
        erc=run(['kicad-cli','sch','erc','--format','json','--output',str(review/'schematic_erc.json'),str(source)])
        (review/'schematic_erc_log.txt').write_text(erc.stdout+erc.stderr)
    after={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [cad/(NAME+'.kicad_pcb'),cad/(NAME+'.kicad_pro'),args.components] if p.exists()}
    if baseline!=after:raise RuntimeError('Source PCB, project or component manifest changed while exporting.')
    print(json.dumps({'manifest':manifest,'netlist_check':result,'erc_stdout':erc.stdout,'unchanged_source_hashes':after},indent=2))


def compare_connected_netlist(components,path,syms):
    root=ET.parse(path).getroot();byref={c['ref']:c for c in components}
    expected={};nc=set()
    for ref,c in byref.items():
        nums=set(c['pins'])|set(syms.get(ref).pins if ref in syms else [])
        for n in nums:
            if c['pins'].get(n) is None:nc.add((ref,n))
            else:expected.setdefault(c['pins'][n],set()).add((ref,n))
    actual={};node_to_net={}
    for net in root.findall('./nets/net'):
        nodes={(n.attrib['ref'],n.attrib['pin']) for n in net.findall('node') if not n.attrib['ref'].startswith('#')}
        if nodes:actual[net.attrib['name']]=nodes
        for node in nodes:node_to_net[node]=net.attrib['name']
    errors=[];mapping={};used={}
    for name,nodes in expected.items():
        exported_names={node_to_net.get(n) for n in nodes}
        if len(exported_names)!=1 or None in exported_names:
            errors.append({'expected_net':name,'problem':'split or missing pins','exported_nets':sorted(str(n) for n in exported_names)});continue
        got=next(iter(exported_names));mapping[name]=got
        if actual[got]!=nodes:
            errors.append({'expected_net':name,'exported_net':got,'missing':sorted(nodes-actual[got]),'extra':sorted(actual[got]-nodes)})
        if got in used:errors.append({'problem':'two expected nets merged','nets':[used[got],name],'exported_net':got})
        used[got]=name
        # Prefixes are KiCad hierarchy paths, never a substitute for partition equality.
        if got.split('/')[-1]!=name:errors.append({'expected_net':name,'exported_net':got,'problem':'unexpected canonical name'})
    for node in nc:
        got=node_to_net.get(node)
        if got is not None and (not got.startswith('unconnected-') or actual[got]!={node}):
            errors.append({'pin':node,'problem':'NC pin is connected','exported_net':got,'members':sorted(actual[got])})
    exported_refs={c.attrib['ref'] for c in root.findall('./components/comp') if not c.attrib['ref'].startswith('#')}
    missing=sorted(set(byref)-exported_refs);extra=sorted(exported_refs-set(byref))
    if missing or extra:errors.append({'missing_components':missing,'extra_components':extra})
    return {'pass':not errors,'connected_pin_count':sum(map(len,expected.values())),'nc_pin_count':len(nc),'component_count':len(exported_refs),
            'expected_net_count':len(expected),'one_to_one_net_partition_match':not errors,'errors':errors,'missing_components':missing,'extra_components':extra,'pin_net_mismatches':errors,
            'net_name_mapping':mapping,'note':'Exact equality of every expected net pin/ref set with one exported net. All NC pins are checked. Only KiCad hierarchy prefixes are normalized; no split or merged nets are accepted.'}


if __name__=='__main__':main()
