"""Create extended A–F paper assets from saved matched PV result artifacts."""
import csv,hashlib,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'docs/experiment_results/pv_matched_abc_v1'
CONTROL=ROOT/'docs/experiment_results/pv_matched_controls_v1'
OUT=BASE/'paper_assets'
NAMES={'A':'DINO linear','B':'Text linear','C':'Aligned fusion','D':'DINO nonlinear','E':'Text nonlinear','F':'Shuffled fusion'}
COLORS={'A':'#28517a','B':'#a56730','C':'#35734c','D':'#7191ae','E':'#d2a374','F':'#a34f4f'}


def main():
    p=json.loads((BASE/'summary.json').read_text()); c=json.loads((CONTROL/'summary.json').read_text()); v=json.loads((CONTROL/'verification.json').read_text()); results=p['results']+c['results']; group=lambda a:[r for r in results if r['arm']==a]
    OUT.mkdir(parents=True,exist_ok=True)
    def fmt(vals): return f'{np.mean(vals):.4f} ± {np.std(vals,ddof=1):.4f}'
    with (OUT/'extended_main_results.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['arm','method','modality','parameters','macro_f1_mean_sd','balanced_accuracy_mean_sd','accuracy_mean_sd']);
        for a in 'ABCDEF':
            r=group(a); w.writerow([a,NAMES[a],{'A':'visual','B':'semantic','C':'aligned visual + semantic','D':'visual','E':'semantic','F':'visual + shuffled semantic'}[a],r[0]['trainable_parameters']]+[fmt([x['test'][k] for x in r]) for k in ('macro_f1','balanced_accuracy','accuracy')])
    with (OUT/'extended_seed_results.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['arm','method','seed','parameters','selected_epoch','validation_macro_f1','test_macro_f1','test_balanced_accuracy','test_accuracy']);
        for r in results: w.writerow([r['arm'],NAMES[r['arm']],r['seed'],r['trainable_parameters'],r['selected_epoch'],r['validation_macro_f1'],r['test']['macro_f1'],r['test']['balanced_accuracy'],r['test']['accuracy']])
    plt.rcParams.update({'font.size':8,'axes.titlesize':9,'axes.labelsize':8,'xtick.labelsize':7,'ytick.labelsize':7,'svg.fonttype':'none'})
    def save(fig,name):
        fig.savefig(OUT/(name+'.png'),dpi=300,bbox_inches='tight'); fig.savefig(OUT/(name+'.svg'),bbox_inches='tight'); plt.close(fig)
    fig,ax=plt.subplots(figsize=(6.6,2.8));
    for i,a in enumerate('ABCDEF'):
        vals=[r['test']['macro_f1'] for r in group(a)]; ax.bar(i,np.mean(vals),color=COLORS[a],width=.64); ax.errorbar(i,np.mean(vals),yerr=np.std(vals,ddof=1),fmt='none',ecolor='black',capsize=2); ax.scatter(i+np.array([-.12,0,.12]),vals,s=12,color='black',zorder=3)
    ax.set(ylim=(0,1),ylabel='Matched PV test macro-F1',xticks=range(6),xticklabels=[NAMES[a].replace(' ','\n') for a in 'ABCDEF']); fig.tight_layout(); save(fig,'extended_capacity_modality')
    fig,ax=plt.subplots(figsize=(3.5,2.7));
    for seed in [42,0,1]:
        aligned=next(r for r in group('C') if r['seed']==seed)['test']['macro_f1']; shuffled=next(r for r in group('F') if r['seed']==seed)['test']['macro_f1']; ax.plot([0,1],[aligned,shuffled],marker='o',lw=1,label=f'Seed {seed}')
    ax.set(ylim=(0,1),xticks=[0,1],xticklabels=['Aligned','Shuffled'],ylabel='Matched PV test macro-F1'); ax.legend(frameon=False); fig.tight_layout(); save(fig,'aligned_vs_shuffled')
    fig,ax=plt.subplots(figsize=(6.8,2.8)); labels=['Bacterial\nspot','Early\nblight','Late\nblight','Leaf\nmold','Septoria','Mosaic\nvirus']; x=np.arange(6)
    for j,k in enumerate(['D','F']):
        vals=np.array([item[f'C_minus_{k}_recall'] for item in v['per_class_recall_deltas']]); means=vals.mean(axis=1); std=vals.std(axis=1,ddof=1); ax.bar(x+(j-.5)*.34,means,.34,label=f'Aligned − {NAMES[k]}',color=COLORS[k],yerr=std,capsize=2)
    ax.axhline(0,color='black',lw=.6); ax.set(xticks=x,xticklabels=labels,ylabel='Recall difference'); ax.legend(frameon=False,fontsize=7); fig.tight_layout(); save(fig,'control_per_class_delta')
    descriptions={
      'extended_main_results.csv':('Matched PV test A–F scores, mean ± sample SD.','D/E are nonlinear controls with 264,710 parameters versus C/F with 527,622.','Seeds reuse the same test set; no significance inference.'),
      'extended_seed_results.csv':('Matched PV validation selection and test metrics by seed.','Each model was selected using PV validation macro-F1.','Three seeds are not independent test sets.'),
      'extended_capacity_modality':('Matched PV test macro-F1 across A–F; points are seeds and error bars sample SD.','D/E provide nonlinear single-modality controls; F uses splitwise shuffled semantics.','D/E do not exactly match C/F parameter count.'),
      'aligned_vs_shuffled':('Aligned versus splitwise-shuffled fusion macro-F1, paired by seed.','Lines show the direction and magnitude per seed.','One deterministic shuffle per seed; shared test images.'),
      'control_per_class_delta':('Per-class recall difference of aligned fusion versus D and F.','Bars show the mean and error bars sample SD across seeds.','Class-level differences are descriptive and test set is reused.')}
    manifest={k:dict(source=['../summary.json','../../pv_matched_controls_v1/summary.json','../../pv_matched_controls_v1/verification.json'],configuration=['../config.json','../../pv_matched_controls_v1/config.json'],generator='scripts/build_pv_matched_control_assets.py',caption=x[0],interpretation=x[1],limitation=x[2]) for k,x in descriptions.items()}
    manifest['_generator_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(); (OUT/'control_asset_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Generated extended table and three figure groups')


if __name__=='__main__': main()
