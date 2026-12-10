"""Build exact-capacity comparison tables and figures from saved PV results."""
import csv,hashlib,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'docs/experiment_results/pv_matched_abc_v1'
CONTROL=ROOT/'docs/experiment_results/pv_matched_controls_v1'
EXACT=ROOT/'docs/experiment_results/pv_matched_exact_controls_v1'
OUT=BASE/'paper_assets'
NAMES={'C':'Aligned fusion','H':'Duplicated DINO','G':'Zero semantic','F':'Shuffled semantic'}
COLORS={'H':'#28517a','G':'#a56730','F':'#9b4e4e'}


def main():
    results=[]
    for p in (BASE,CONTROL,EXACT): results+=json.loads((p/'summary.json').read_text())['results']
    verified=json.loads((EXACT/'verification.json').read_text()); by={(r['arm'],r['seed']):r for r in results}; seeds=[42,0,1]
    def stat(a,k):
        vals=[by[a,s]['test'][k] for s in seeds]; return f'{np.mean(vals):.4f} ± {np.std(vals,ddof=1):.4f}'
    with (OUT/'exact_capacity_results.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['arm','method','parameters','seed_42_macro_f1','seed_0_macro_f1','seed_1_macro_f1','macro_f1_mean_sd','balanced_accuracy_mean_sd','accuracy_mean_sd'])
        for a in 'CHGF': w.writerow([a,NAMES[a],by[a,42]['trainable_parameters']]+[by[a,s]['test']['macro_f1'] for s in seeds]+[stat(a,k) for k in ('macro_f1','balanced_accuracy','accuracy')])
    with (OUT/'exact_capacity_parameters.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['arm','method','trainable_parameters','input_branch_1','input_branch_2'])
        for a,b2 in [('C','aligned semantic'),('H','same DINO CLS'),('G','all-zero vector'),('F','within-split shuffled semantic')]: w.writerow([a,NAMES[a],by[a,42]['trainable_parameters'],'DINO CLS',b2])
    with (OUT/'exact_capacity_seed_deltas.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['seed','C_minus_H','C_minus_G','C_minus_F']); w.writerows([s]+[verified['seed_deltas'][str(s)][f'C_minus_{a}'] for a in 'HGF'] for s in seeds)
    plt.rcParams.update({'font.size':8,'axes.titlesize':9,'axes.labelsize':8,'xtick.labelsize':7,'ytick.labelsize':7,'svg.fonttype':'none'})
    def save(fig,name):
        fig.savefig(OUT/(name+'.png'),dpi=300,bbox_inches='tight'); fig.savefig(OUT/(name+'.svg'),bbox_inches='tight'); plt.close(fig)
    fig,ax=plt.subplots(figsize=(4.4,2.8)); markers=['o','s','^']
    for j,a in enumerate('HGF'):
        vals=[verified['seed_deltas'][str(s)][f'C_minus_{a}'] for s in seeds]
        ax.bar(j,np.mean(vals),.55,color=COLORS[a],alpha=.8); ax.errorbar(j,np.mean(vals),yerr=np.std(vals,ddof=1),fmt='none',ecolor='black',capsize=2)
        for k,(s,v) in enumerate(zip(seeds,vals)): ax.scatter(j+(k-1)*.13,v,c='black',marker=markers[k],s=18,label=f'Seed {s}' if j==0 else None,zorder=3)
    ax.axhline(0,color='black',lw=.7); ax.set(xticks=range(3),xticklabels=['C − H','C − G','C − F'],ylabel='Paired test macro-F1 difference'); ax.legend(frameon=False,ncol=3,fontsize=7); fig.tight_layout(); save(fig,'exact_capacity_seed_deltas')
    fig,ax=plt.subplots(figsize=(6.8,2.8)); labels=['Bacterial\nspot','Early\nblight','Late\nblight','Leaf\nmold','Septoria','Mosaic\nvirus']; pos=np.arange(6)
    for j,a in enumerate('HGF'):
        vals=np.array([q[f'C_minus_{a}_recall'] for q in verified['per_class_recall_deltas']]); ax.bar(pos+(j-1)*.25,vals.mean(axis=1),.25,yerr=vals.std(axis=1,ddof=1),capsize=2,color=COLORS[a],label='C − '+a)
    ax.axhline(0,color='black',lw=.7); ax.set(xticks=pos,xticklabels=labels,ylabel='Recall difference'); ax.legend(frameon=False,ncol=3); fig.tight_layout(); save(fig,'exact_capacity_class_deltas')
    notes={
       'exact_capacity_results.csv':('Matched PV test scores for aligned fusion and exact-architecture controls.','All four arms have 527,622 parameters.','Three seeds reuse the same PV test images.'),
       'exact_capacity_parameters.csv':('Trainable parameter counts and branch inputs for C/H/G/F.','Branches use the same architecture; H has independent DINO projections.','Same parameter count does not imply identical optimization.'),
       'exact_capacity_seed_deltas.csv':('Paired aligned-fusion minus control macro-F1 by seed.','Positive values favor aligned fusion.','One fixed semantic shuffle per F seed.'),
       'exact_capacity_seed_deltas':('Paired test macro-F1 differences; points are seeds and bars mean ± sample SD.','Positive values favor aligned fusion.','No significance inference from three reused test-set seeds.'),
       'exact_capacity_class_deltas':('Per-class recall differences of C versus H/G/F; bars are mean ± sample SD.','Positive values favor aligned fusion.','Class-level results are descriptive; same test set and three seeds.')}
    manifest={k:dict(source=['../summary.json','../../pv_matched_controls_v1/summary.json','../../pv_matched_exact_controls_v1/summary.json','../../pv_matched_exact_controls_v1/verification.json'],configuration=['../config.json','../../pv_matched_controls_v1/config.json','../../pv_matched_exact_controls_v1/config.json'],generator='scripts/build_pv_exact_control_assets.py',caption=v[0],interpretation=v[1],limitation=v[2]) for k,v in notes.items()}
    manifest['_generator_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(); (OUT/'exact_capacity_asset_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n'); print('Generated exact-capacity assets')


if __name__=='__main__': main()
