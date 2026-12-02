#!/usr/bin/python3
"""Show native PCB copper and component geometry before and after T1.

This is an engineering drawing from KiCad data, not an illustrative render.
"""
from pathlib import Path
import json, hashlib
import pcbnew as k
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from matplotlib.transforms import Affine2D
from matplotlib.lines import Line2D

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'review/tmc_t1_root'
PREFIX='TMC6460_R2_01_RP1_S2_T1'
before=json.loads((ROOT/'sources/baseline_rp1_s2_semantics.json').read_text())
afterboard=k.LoadBoard(str(ROOT/'cad/TMC6460_R2_01.kicad_pcb'))
import sys
sys.path.insert(0,str(ROOT/'engineering'))
from tmc_t1_export import read_board
after=read_board(ROOT/'cad/TMC6460_R2_01.kicad_pcb')
COLORS={'VCP':'#d45918','CPO':'#216cb1','CPI':'#9742b3','TMC_1V8':'#008996','IREF':'#ad6d15'}
MOVE=['C201','C202','C206','C208','C209','R201']
fig,axs=plt.subplots(1,2,figsize=(14,8.8),dpi=190)
fig.patch.set_facecolor('#f5f7fa')
for ax,snapshot,label in zip(axs,[before,after],['A   RP1 S2 baseline','B   T1 integrated design']):
    ax.set_facecolor('white');ax.set_aspect('equal')
    ax.set_xlim(4.8,16.5);ax.set_ylim(19.6,4.65)
    ax.set_xticks(range(5,17));ax.set_yticks(range(5,20));ax.tick_params(labelsize=7)
    ax.grid(True,color='#e0e6ed',linewidth=.45,zorder=0)
    ax.set_xlabel('PCB x (mm)');ax.set_ylabel('PCB y (mm)')
    for tr in snapshot['tracks'].values():
        if tr['kind']!='track' or tr['layer']!='F.Cu':continue
        a,b=tr['start'],tr['end']
        ax.plot([a[0],b[0]],[a[1],b[1]],color='#c6cdd4',alpha=.52,lw=.65,zorder=1)
    for ref,fp in snapshot['footprints'].items():
        for p in fp['pads']:
            # These footprints are on F.Cu except the rear test lands.
            if fp['side']!='F.Cu':continue
            x,y=p['xy'];w,h=p['size'];ep=ref=='U2' and p['number']=='39'
            patch=Rectangle((x-w/2,y-h/2),w,h,facecolor='#d8e9df' if ep else '#e6eaf0',
                edgecolor='#6d9980' if ep else '#a7b2bd',linewidth=.5,zorder=2)
            patch.set_transform(Affine2D().rotate_deg_around(x,y,-p['rotation'])+ax.transData)
            ax.add_patch(patch)
    for tr in snapshot['tracks'].values():
        net=tr['net'].split('/')[-1]
        if tr['kind']=='via':
            x,y=tr['xy']
            if not (4.8<x<16.5 and 4.65<y<19.6):continue
            if net=='GND':
                ax.add_patch(Circle((x,y),tr['diameter']/2,fc='#cae5d6',ec='#528464',lw=.5,zorder=3))
                ax.add_patch(Circle((x,y),tr['drill']/2,fc='white',ec='none',zorder=4))
            elif net in COLORS:
                ax.add_patch(Circle((x,y),.13,fc='white',ec=COLORS[net],lw=1.3,zorder=7))
        elif net in COLORS:
            a,b=tr['start'],tr['end']
            ax.plot([a[0],b[0]],[a[1],b[1]],color=COLORS[net],lw=1.8,
                ls='-' if tr['layer']=='F.Cu' else '--',solid_capstyle='round',zorder=6)
    ax.add_patch(Rectangle((7.5,10.5),7,5,fill=False,ec='#607383',lw=.8,zorder=8))
    ax.text(11,12.8,'U2\nTMC6460\nEP = GND',ha='center',va='center',fontsize=10,color='#355d49',zorder=10)
    for ref in MOVE:
        fp=snapshot['footprints'][ref];x,y=fp['xy']
        ax.text(x,y,ref,ha='center',va='center',fontsize=8.0,color='#15334d',fontweight='bold',
            bbox=dict(boxstyle='round,pad=.14',facecolor='white',edgecolor='#b9c6cf',alpha=.96),zorder=11)
    ax.set_title(label,loc='left',fontsize=12,fontweight='bold',pad=10)
fig.suptitle('TMC6460   |   Local routing changes',x=.06,ha='left',fontsize=17,fontweight='bold',y=.976)
fig.text(.06,.925,'Native PCB geometry. Dashed = inner/back copper. All views use top-side coordinates.',fontsize=10,color='#546676')
handles=[Line2D([0],[0],color=c,lw=2,label=n) for n,c in COLORS.items()]
handles += [Line2D([0],[0],marker='o',color='#528464',markerfacecolor='#cae5d6',linestyle='',label='GND via')]
fig.legend(handles=handles,loc='lower left',bbox_to_anchor=(.055,.07),ncol=6,frameon=False,fontsize=8.5)
fig.text(.06,.046,'The drawing shows actual copper centerlines and pad locations. Plane current spreading is not represented as a trace.',fontsize=8,color='#546676')
fig.text(.06,.026,'New PCB SHA-256: '+after['source_sha256'],fontsize=7.6,color='#546676')
fig.subplots_adjust(left=.065,right=.98,top=.87,bottom=.17,wspace=.19)
fig.savefig(ROOT/(PREFIX+'_routing.png'),dpi=190)
fig.savefig(OUT/'routing_comparison.svg')
print(ROOT/(PREFIX+'_routing.png'))
