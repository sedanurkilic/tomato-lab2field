"""Build frozen evaluation paper assets from saved metrics, after evaluation only."""
import csv,hashlib,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/experiment_results/plantdoc_external_frozen_v1'
ASSETS=OUT/'paper_assets'
NAMES={'A':'DINO linear','B':'Semantic linear','C':'Aligned fusion','H':'Duplicated DINO','G':'Zero semantic','F':'Shuffled semantic'}
COLORS={'A':'#28517a','B':'#a56730','C':'#35734c','H':'#7191ae','G':'#d2a374','F':'#a34f4f'}


def main():
    summary=json.loads((OUT/'evaluation_summary.json').read_text()); coverage=json.loads((OUT/'semantic_coverage_status.json').read_text()); cfg=json.loads((OUT/'frozen_config.json').read_text()); results=summary['results']; seeds=[42,0,1]; arms='ABCHGF'; by={(r['arm'],r['seed']):r for r in results}; classes=cfg['class_order']
    sources={}
    for exp in ('pv_matched_abc_v1','pv_matched_controls_v1','pv_matched_exact_controls_v1'):
        for r in json.loads((ROOT/'docs/experiment_results'/exp/'summary.json').read_text())['results']: sources[(r['arm'],r['seed'])]=r
    ASSETS.mkdir(parents=True,exist_ok=True)
    def fmt(x): return f'{np.mean(x):.4f} ± {np.std(x,ddof=1):.4f}'
    def savecsv(name,header,rows):
        with (ASSETS/name).open('w',newline='') as f:
            w=csv.writer(f);w.writerow(header);w.writerows(rows)
    savecsv('pv_plantdoc_results.csv',['arm','method','PV_macro_f1_mean_sd','PD_macro_f1_mean_sd','gap_mean_sd','PD_balanced_accuracy_mean_sd','PD_accuracy_mean_sd','matched_n'],[[a,NAMES[a]]+[fmt([by[a,s][k] for s in seeds]) for k in ('pv_matched_test_macro_f1','pv_to_pd_macro_f1_gap')][:1]+[fmt([by[a,s]['plantdoc']['macro_f1'] for s in seeds]),fmt([by[a,s]['pv_to_pd_macro_f1_gap'] for s in seeds]),fmt([by[a,s]['plantdoc']['balanced_accuracy'] for s in seeds]),fmt([by[a,s]['plantdoc']['accuracy'] for s in seeds]),summary['matched_n']] for a in arms])
    savecsv('full_matched_sensitivity.csv',['seed','full_n','matched_n','full_macro_f1','matched_macro_f1'],[[s,summary['full_n'],summary['matched_n'],by['A',s]['full_plantdoc']['macro_f1'],by['A',s]['plantdoc']['macro_f1']] for s in seeds])
    savecsv('per_class_pv_pd_delta.csv',['arm','class','PV_recall_mean_sd','PD_recall_mean_sd','PV_minus_PD_recall_mean_sd'],[[a,name,fmt([sources[a,s]['test']['per_class_recall'][i] for s in seeds]),fmt([by[a,s]['plantdoc']['per_class_recall'][i] for s in seeds]),fmt([sources[a,s]['test']['per_class_recall'][i]-by[a,s]['plantdoc']['per_class_recall'][i] for s in seeds])] for a in arms for i,name in enumerate(classes)])
    plt.rcParams.update({'font.size':8,'axes.titlesize':9,'axes.labelsize':8,'xtick.labelsize':7,'ytick.labelsize':7,'svg.fonttype':'none'})
    def save(fig,name): fig.savefig(ASSETS/(name+'.png'),dpi=300,bbox_inches='tight');fig.savefig(ASSETS/(name+'.svg'),bbox_inches='tight');plt.close(fig)
    fig,ax=plt.subplots(figsize=(6.8,2.8))
    for i,a in enumerate(arms):
        vals=[by[a,s]['pv_to_pd_macro_f1_gap'] for s in seeds]; ax.bar(i,np.mean(vals),color=COLORS[a]);ax.errorbar(i,np.mean(vals),yerr=np.std(vals,ddof=1),fmt='none',ecolor='black',capsize=2);ax.scatter(i+np.array([-.12,0,.12]),vals,s=12,c='black',zorder=3)
    ax.axhline(0,color='black',lw=.7);ax.set(xticks=range(6),xticklabels=[NAMES[a].replace(' ','\n') for a in arms],ylabel='PV − PlantDoc macro-F1');fig.tight_layout();save(fig,'pv_pd_gap')
    def comparison(name,arms_selected):
        fig,ax=plt.subplots(figsize=(4.5 if len(arms_selected)==4 else 3.5,2.8))
        for i,a in enumerate(arms_selected):
            vals=[by[a,s]['plantdoc']['macro_f1'] for s in seeds]; ax.bar(i,np.mean(vals),color=COLORS[a]);ax.errorbar(i,np.mean(vals),yerr=np.std(vals,ddof=1),fmt='none',ecolor='black',capsize=2);ax.scatter(i+np.array([-.12,0,.12]),vals,s=12,c='black',zorder=3)
        ax.set(ylim=(0,1),xticks=range(len(arms_selected)),xticklabels=[NAMES[a].replace(' ','\n') for a in arms_selected],ylabel='Matched PlantDoc macro-F1');fig.tight_layout();save(fig,name)
    comparison('plantdoc_abc','ABC');comparison('plantdoc_capacity_controls','CHGF')
    labels=['Bacterial\nspot','Early\nblight','Late\nblight','Leaf\nmold','Septoria','Mosaic\nvirus']; pos=np.arange(6);fig,ax=plt.subplots(figsize=(6.8,2.8))
    for j,a in enumerate('ABC'):
        vals=np.array([by[a,s]['plantdoc']['per_class_recall'] for s in seeds]);ax.bar(pos+(j-1)*.25,vals.mean(axis=0),.25,yerr=vals.std(axis=0,ddof=1),capsize=2,label=NAMES[a],color=COLORS[a])
    ax.set(ylim=(0,1),xticks=pos,xticklabels=labels,ylabel='PlantDoc recall');ax.legend(frameon=False,ncol=3);fig.tight_layout();save(fig,'plantdoc_per_class_recall')
    fig,axs=plt.subplots(1,3,figsize=(7,2.3),constrained_layout=True); short=['BS','EB','LB','LM','SP','MV']
    for ax,a in zip(axs,'ABC'):
        m=np.sum([by[a,s]['plantdoc']['confusion_matrix'] for s in seeds],axis=0);den=m.sum(axis=1,keepdims=True);rate=np.divide(m,den,out=np.zeros_like(m,dtype=float),where=den!=0);im=ax.imshow(rate,vmin=0,vmax=1,cmap='Blues');ax.set(title=NAMES[a],xticks=range(6),yticks=range(6),xticklabels=short,yticklabels=short,xlabel='Predicted',ylabel='True')
        for i in range(6):
            for j in range(6): ax.text(j,i,f'{rate[i,j]:.2f}',ha='center',va='center',fontsize=5,color='white' if rate[i,j]>.55 else 'black')
    fig.colorbar(im,ax=axs,shrink=.75,label='Pooled row fraction');save(fig,'plantdoc_confusion_matrices')
    fig,ax=plt.subplots(figsize=(3.5,2.5)); vals=[coverage['valid'],coverage['unresolved']];ax.bar(['Valid','Excluded'],vals,color=['#28517a','#d88b3a']);ax.set(ylabel='PlantDoc images',ylim=(0,coverage['total']*1.12));
    for i,n in enumerate(vals):ax.text(i,n+coverage['total']*.02,str(n),ha='center')
    fig.tight_layout();save(fig,'plantdoc_semantic_coverage')
    notes={'pv_plantdoc_results.csv':('Matched PV and PlantDoc macro-F1 and gaps.','All arms use the same valid target IDs.','Target has historical exposure; no causal claim.'),'full_matched_sensitivity.csv':('DINO full versus matched PlantDoc test.','Uses identical frozen A checkpoints.','Semantic exclusion may be nonrandom.'),'per_class_pv_pd_delta.csv':('Per-class source and target recall and difference.','Class means are descriptive.','Different images and class distributions across domains.'),'pv_pd_gap':('PV minus PlantDoc macro-F1, points indicate seeds.','A smaller gap is descriptive.','Target previously exposed; gap alone is not causality.'),'plantdoc_abc':('Matched PlantDoc A/B/C macro-F1.','Points are seeds.','Shared target set; 3 seeds do not establish significance.'),'plantdoc_capacity_controls':('Matched PlantDoc aligned and capacity controls.','Compare C to H/G/F.','F uses one seeded shuffle per run.'),'plantdoc_per_class_recall':('Matched PlantDoc A/B/C per-class recall.','Bars mean ± sample SD.','No independent test samples across seeds.'),'plantdoc_confusion_matrices':('Row-normalized confusion counts pooled over seeds.','Each target image contributes once per seed.','Pooled observations are not independent.'),'plantdoc_semantic_coverage':('PlantDoc semantic inclusion and exclusions.','No manual repairs.','Missingness may be nonrandom.')}
    manifest={k:dict(source=['../evaluation_summary.json','../semantic_coverage_status.json','../frozen_config.json'],generator='scripts/build_plantdoc_external_assets.py',caption=v[0],interpretation=v[1],limitation=v[2]) for k,v in notes.items()}
    manifest['per_class_pv_pd_delta.csv']['source'] += ['../../pv_matched_abc_v1/summary.json','../../pv_matched_controls_v1/summary.json','../../pv_matched_exact_controls_v1/summary.json']
    manifest['_generator_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();(ASSETS/'asset_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('Generated',len(notes),'asset groups')


if __name__=='__main__':main()
