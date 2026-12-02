from pathlib import Path
import pcbnew as k,json,math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
from matplotlib.transforms import Affine2D
from matplotlib.lines import Line2D
ROOT=Path('/workspace/scratch/36ac7ea94f55/tmc6460_r2_rp1_s2_t1/working');OUT=ROOT/'review/tmc_t1';b=k.LoadBoard(str(ROOT/'cad/TMC6460_R2_01.kicad_pcb'))
R=json.loads((OUT/'before_after_paths.json').read_text());after=R['after']['routes']
def xy(v):return k.ToMM(v.x),k.ToMM(v.y)
def ending(s):return s.rsplit('/',1)[-1]
colors={'VCP':'#de5812','CPO':'#1263af','CPI':'#8e37a4','TMC_1V8':'#00869e','GND':'#197a45','+3V3':'#89611a','IREF':'#a43e6b'}
fig,axs=plt.subplots(1,2,figsize=(15.5,9.1),dpi=180);fig.patch.set_facecolor('#f5f7fa')
for ax in axs:
 ax.set_aspect('equal');ax.set_facecolor('white');ax.set_xlabel('PCB x (mm)');ax.set_ylabel('PCB y (mm)');ax.set_xticks(range(4,20));ax.set_yticks(range(4,21));ax.tick_params(labelsize=8);ax.grid(True,color='#e2e7ed',lw=.5,zorder=0)
 for t in b.GetTracks():
  if isinstance(t,k.PCB_VIA) or t.GetLayer()!=k.F_Cu:continue
  p=xy(t.GetStart());q=xy(t.GetEnd());ax.plot([p[0],q[0]],[p[1],q[1]],color='#cad1d8',lw=.6,alpha=.5,zorder=1)
 for f in b.GetFootprints():
  for p in f.Pads():
   if not p.IsOnLayer(k.F_Cu):continue
   x,y=xy(p.GetPosition());w,h=xy(p.GetSize());ep=f.GetReference()=='U2' and p.GetNumber()=='39';rect=Rectangle((x-w/2,y-h/2),w,h,facecolor='#dceadd' if ep else '#e6ebef',edgecolor='#91ad95' if ep else '#9faeba',lw=.5,zorder=2)
   rect.set_transform(Affine2D().rotate_deg_around(x,y,-p.GetOrientationDegrees())+ax.transData);ax.add_patch(rect)
 ax.add_patch(Rectangle((7.5,10.5),7,5,fill=False,ec='#5f7183',lw=.8,zorder=2))
 for v in b.GetTracks():
  if isinstance(v,k.PCB_VIA) and v.GetNetname()=='GND':
   p=xy(v.GetPosition());ax.add_patch(Circle(p,k.ToMM(v.GetWidth(k.F_Cu))/2,fc='#c3e1cd',ec='#45865b',lw=.6,zorder=4));ax.add_patch(Circle(p,k.ToMM(v.GetDrillValue())/2,fc='white',ec='none',zorder=5))
 ax.text(11,13,'U2\nTMC6460\nEP = GND',ha='center',va='center',fontsize=9,color='#365b45',zorder=7)
def route(ax,name):
 for t in b.GetTracks():
  if ending(t.GetNetname())!=name:continue
  if isinstance(t,k.PCB_VIA):
   p=xy(t.GetPosition());ax.add_patch(Circle(p,k.ToMM(t.GetWidth(k.F_Cu))/2,fc='white',ec=colors[name],lw=1.6,zorder=9));continue
  p=xy(t.GetStart());q=xy(t.GetEnd());ax.plot([p[0],q[0]],[p[1],q[1]],color=colors[name],lw=2,ls='-' if t.GetLayer()==k.F_Cu else ':',zorder=6,solid_capstyle='round')
def note(ax,text,point,label,color='black'):
 ax.annotate(text,xy=point,xytext=label,ha='left',va='center',fontsize=8,color=color,bbox=dict(boxstyle='round,pad=.3',fc='white',ec='#cfd7e0',alpha=.98),arrowprops=dict(arrowstyle='-',color=color,lw=.8),zorder=20)
a=axs[0]
for n in ['VCP','CPO','CPI']:route(a,n)
note(a,'C208  1 uF / 50 V',(7,7.125),(9.6,5.3))
note(a,'VCP: 10.20 -> 3.09 mm\nTwo near-terminal vias; short In3.Cu run',(7.65,8.92),(9.6,6.3),colors['VCP'])
note(a,'C209  47 nF / 50 V',(7.375,8.975),(10,8.0))
note(a,'CPO: 2.98 -> 2.73 mm\nF.Cu, no vias',(7.7,10.55),(10,8.9),colors['CPO'])
note(a,'CPI: 3.93 -> 3.86 mm\nTwo vias removed; F.Cu only',(6.65,10.75),(10,9.85),colors['CPI'])
for num,x,y in [('31',8.25,10.56),('32',7.58,11.5),('33',7.58,12)]:a.text(x+.12,y+.28,num,fontsize=7,zorder=10)
a.set_xlim(4.8,16.3);a.set_ylim(13.4,4.8);a.set_title('A   Shortened charge-pump interconnects',loc='left',fontweight='bold',fontsize=12,pad=14)
a.text(5.05,12.85,'Inner-layer routing shown at the same top-view coordinates.',fontsize=7.6,color='#425264')
a=axs[1]
for n in ['TMC_1V8','IREF']:route(a,n)
for rr in after:
 if (rr['start'],rr['end'])==('U2.4','C201.1') or rr['start'] in ['C201.2','C202.2','R201.2']:
  color=colors['+3V3'] if rr['start']=='U2.4' else colors['GND']
  for p in rr['path']:
   if p['type']=='trace':
    x=p['start'];y=p['end'];a.plot([x[0],y[0]],[x[1],y[1]],color=color,lw=2,zorder=8)
   elif p['type']=='pad_copper':
    x=p['from'];y=p['to'];a.plot([x[0],y[0]],[x[1],y[1]],color=color,lw=2,zorder=8)
note(a,'R201  60.4 kohm / 0.1%\nIREF: 9.97 -> 1.32 mm, no vias',(9.25,16.1),(6.6,14.35),colors['IREF'])
note(a,'C201  1 uF\nSupply trace: 2.24 -> 2.32 mm',(9.475,17.65),(6.6,15.6),colors['+3V3'])
note(a,'C202  2.2 uF\nVDD1V8: 3.75 -> 1.36 mm',(10.25,16.1),(13.7,16.0),colors['TMC_1V8'])
note(a,'C201 local GND via\nPad center to via: 0.44 mm',(7.6,17.35),(6.6,19.35),colors['GND'])
note(a,'C202 local GND via\nPad center to via: 0.25 mm',(10.725,18.4),(13.7,18.65),colors['GND'])
a.text(13.9,14.3,'EP thermal array\n9 vias retained',fontsize=8,color=colors['GND'])
a.set_xlim(6.3,18.6);a.set_ylim(20.3,11.3);a.set_title('B   Local supply returns and IREF',loc='left',fontweight='bold',fontsize=12,pad=14)
fig.suptitle('TMC6460 R2-01 RP1 S2 T1   |   Completed routing changes',fontsize=16,x=.045,ha='left',fontweight='bold',y=.98)
fig.text(.045,.925,'22 x 32 mm, 6 copper layers   |   Native CAD geometry   |   U2 position, side USB-C and rear SWD contacts retained',fontsize=9.6,color='#49596b')
fig.legend(handles=[Line2D([0],[0],color='#49596b',lw=2,label='F.Cu (solid)'),Line2D([0],[0],color='#49596b',lw=2,ls=':',label='In3.Cu (dotted)'),Line2D([0],[0],marker='o',color='#49596b',mfc='white',ls='',label='Signal via'),Line2D([0],[0],marker='o',color='#45865b',mfc='#c3e1cd',ls='',label='GND via')],loc='lower left',bbox_to_anchor=(.04,.077),ncol=4,frameon=False,fontsize=9)
fig.text(.045,.062,'Lengths are planar routed centerlines; vertical via length is excluded. Via fill / planarization / copper cap is required at pad vias.',fontsize=8.2,color='#49596b')
fig.text(.045,.043,'Old C201/C202 ground traces traveled about 4.9 / 6.2 mm before entering the EP; new returns enter the local GND-plane vias.',fontsize=8.2,color='#49596b')
fig.text(.045,.023,'Final native DRC: 0 electrical/mask violations, 0 unconnected; 116 courtyard overlaps and 1 existing copper-sliver warning remain.',fontsize=8.2,color='#49596b')
fig.subplots_adjust(top=.87,bottom=.19,wspace=.17,left=.045,right=.985)
fig.savefig(OUT/'completed_routing.png',dpi=180);fig.savefig(OUT/'completed_routing.svg');print('wrote completed_routing.png/svg')
