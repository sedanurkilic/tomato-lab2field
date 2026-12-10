"""Render tables and source-domain figures from saved experiment results."""
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/experiment_results/pv_matched_abc_v1'
ASSETS=OUT/'paper_assets'
NAMES={'A':'DINO CLS','B':'SigLIP text','C':'Fusion'}
COLORS={'A':'#28517a','B':'#9a652e','C':'#4b7953'}


def csvout(name, header, rows):
    with (ASSETS/name).open('w',newline='') as f:
        w=csv.writer(f); w.writerow(header); w.writerows(rows)


def main():
    s=json.loads((OUT/'summary.json').read_text()); cfg=json.loads((OUT/'config.json').read_text()); results=s['results']; classes=cfg['classes']
    ASSETS.mkdir(parents=True,exist_ok=True)
    def subset(a): return [r for r in results if r['arm']==a]
    def fmt(x): return f"{np.mean(x):.4f} ± {np.std(x,ddof=1):.4f}"
    csvout('main_results.csv',['method','modality','trainable_parameters','macro_f1_mean_sd','balanced_accuracy_mean_sd','accuracy_mean_sd'],[[NAMES[a],{'A':'visual','B':'semantic','C':'visual + semantic'}[a],subset(a)[0]['trainable_parameters']]+[fmt([r['test'][k] for r in subset(a)]) for k in ('macro_f1','balanced_accuracy','accuracy')] for a in 'ABC'])
    csvout('seed_results.csv',['method','seed','parameters','selected_epoch','validation_macro_f1','test_macro_f1','test_balanced_accuracy','test_accuracy'],[[NAMES[r['arm']],r['seed'],r['trainable_parameters'],r['selected_epoch'],r['validation_macro_f1'],r['test']['macro_f1'],r['test']['balanced_accuracy'],r['test']['accuracy']] for r in results])
    csvout('per_class.csv',['class','method','recall_mean_sd','f1_mean_sd'],[[c,NAMES[a],fmt([r['test']['per_class_recall'][i] for r in subset(a)]),fmt([r['test']['per_class_f1'][i] for r in subset(a)])] for i,c in enumerate(classes) for a in 'ABC'])
    csvout('sensitivity.csv',['seed','full_n','matched_n','full_macro_f1','matched_macro_f1','full_balanced_accuracy','matched_balanced_accuracy','full_accuracy','matched_accuracy'],[[r['seed'],r['sensitivity']['full_n'],r['sensitivity']['matched_n']]+[r['sensitivity'][scope][k] for k in ('macro_f1','balanced_accuracy','accuracy') for scope in ('full','matched')] for r in subset('A')])
    plt.rcParams.update({'font.size':8,'axes.titlesize':9,'axes.labelsize':8,'xtick.labelsize':7,'ytick.labelsize':7,'pdf.fonttype':42,'svg.fonttype':'none'})
    def save(fig,name):
        fig.savefig(ASSETS/(name+'.png'),dpi=300,bbox_inches='tight'); fig.savefig(ASSETS/(name+'.svg'),bbox_inches='tight'); plt.close(fig)
    fig,ax=plt.subplots(figsize=(3.5,2.7))
    for i,a in enumerate('ABC'):
        vals=[r['test']['macro_f1'] for r in subset(a)]; ax.bar(i,np.mean(vals),color=COLORS[a],width=.6,alpha=.8); ax.errorbar(i,np.mean(vals),yerr=np.std(vals,ddof=1),color='black',capsize=3,fmt='none'); ax.scatter(np.array([-.12,0,.12])+i,vals,color='black',s=13,zorder=3)
    ax.set(ylim=(0,1),ylabel='PV test macro-F1',xticks=range(3),xticklabels=[NAMES[a] for a in 'ABC']); fig.tight_layout(); save(fig,'macro_f1')
    labels=['Bacterial\nspot','Early\nblight','Late\nblight','Leaf\nmold','Septoria','Mosaic\nvirus']; fig,ax=plt.subplots(figsize=(6.8,2.8)); x=np.arange(6)
    for j,a in enumerate('ABC'):
        vals=np.array([r['test']['per_class_recall'] for r in subset(a)]); ax.bar(x+(j-1)*.25,vals.mean(axis=0),.25,label=NAMES[a],color=COLORS[a],yerr=vals.std(axis=0,ddof=1),capsize=2)
    ax.set(ylim=(0,1),ylabel='Recall',xticks=x,xticklabels=labels); ax.legend(frameon=False,ncol=3); fig.tight_layout(); save(fig,'per_class_recall')
    short=['BS','EB','LB','LM','SP','MV']; fig,axs=plt.subplots(1,3,figsize=(7.0,2.35),constrained_layout=True)
    for ax,a in zip(axs,'ABC'):
        matrix=np.sum([r['test']['confusion_matrix'] for r in subset(a)],axis=0); rates=matrix/matrix.sum(axis=1,keepdims=True); im=ax.imshow(rates,vmin=0,vmax=1,cmap='Blues'); ax.set(title=NAMES[a],xticks=range(6),yticks=range(6),xticklabels=short,yticklabels=short,xlabel='Predicted',ylabel='True');
        for i in range(6):
            for j in range(6): ax.text(j,i,f'{rates[i,j]:.2f}',ha='center',va='center',fontsize=5,color='white' if rates[i,j]>.55 else 'black')
    fig.colorbar(im,ax=axs,shrink=.75,label='Pooled row fraction'); save(fig,'confusion_matrices')
    fig,axs=plt.subplots(2,3,figsize=(7,4.2),constrained_layout=True)
    seed_colors={42:'#28517a',0:'#9a652e',1:'#4b7953'}
    for col,a in enumerate('ABC'):
        for r in subset(a):
            h=json.loads((OUT/f"{a}_seed_{r['seed']}_history.json").read_text()); epochs=[z['epoch'] for z in h]; color=seed_colors[r['seed']]
            axs[0,col].plot(epochs,[z['train_loss'] for z in h],color=color,lw=1,label=str(r['seed']))
            axs[0,col].plot(epochs,[z['validation_loss'] for z in h],color=color,lw=1,linestyle='--')
            axs[1,col].plot(epochs,[z['validation_macro_f1'] for z in h],color=color,lw=1)
        axs[0,col].set(title=NAMES[a],ylim=(0,None)); axs[1,col].set(xlabel='Epoch',ylim=(0,1))
    axs[0,0].set_ylabel('Cross-entropy'); axs[1,0].set_ylabel('Validation macro-F1')
    axs[0,-1].legend(title='Seed; dashed = val',frameon=False,fontsize=6,title_fontsize=6); save(fig,'learning_curves')
    cohort=json.loads((ROOT/'docs/experiment_results/pv_v2_matched_semantic_dataset/summary.json').read_text()); keys=['train','validation','test']; splits=['Train','Validation','Test']; included=np.array([cohort['included_by_split'][k] for k in keys]); excluded=np.array([cohort['excluded_by_split'][k] for k in keys]); fig,ax=plt.subplots(figsize=(3.5,2.5)); pos=np.arange(3); ax.bar(pos,included,label='Included',color='#28517a'); ax.bar(pos,excluded,bottom=included,label='Excluded',color='#d88b3a'); ax.set(xticks=pos,xticklabels=splits,ylabel='Images',ylim=(0,6200)); ax.legend(frameon=False); 
    for i,(n,e) in enumerate(zip(included,excluded)): ax.text(i,n+e+100,f'{n:,} + {e}',ha='center',fontsize=7)
    fig.tight_layout(); save(fig,'cohort_exclusions')
    notes={
      'main_results.csv':('Matched PV test results across three seeds.','C has a larger head.','Three seeds do not establish significance.'),
      'seed_results.csv':('Matched PV test and selected validation scores per seed.','Selection uses validation macro-F1.','Same test images recur across seeds.'),
      'per_class.csv':('Per-class PV test recall and F1, mean ± sample SD.','Class-level changes are descriptive.','Small class-specific differences may be unstable.'),
      'sensitivity.csv':('Visual-only matched versus full PV test performance.','Same selected models and predictions are used.','Subset difference is descriptive and not random missingness.'),
      'macro_f1':('Matched PV test macro-F1 by method; points are seeds, error bars sample SD.','Compare seeds and capacity jointly.','Points reuse the same test images; n=3.'),
      'per_class_recall':('Matched PV test recall by class; error bars sample SD over seeds.','Class gains and losses are descriptive.','The same images recur across seeds.'),
      'confusion_matrices':('Row-normalized confusion counts pooled across three seeds.','Rows are true classes; values are proportions.','Each test image appears three times; pooled counts are not independent observations.'),
      'learning_curves':('Training and validation cross-entropy and validation macro-F1 by epoch and seed.','Solid loss is train, dashed loss is validation; selection uses validation macro-F1.','Loss scales differ across panels; curves are descriptive.'),
      'cohort_exclusions':('Frozen PV cohort inclusion and exclusions by split.','Numbers above bars are included + excluded.','Exclusions need not be missing at random.')}
    manifest={k:dict(source=['../summary.json','../config.json'] + (['../{A,B,C}_seed_<seed>_history.json'] if k=='learning_curves' else []),generator='scripts/build_pv_matched_abc_assets.py',caption=v[0],interpretation=v[1],limitation=v[2]) for k,v in notes.items()}
    manifest['cohort_exclusions']['source']=['../../pv_v2_matched_semantic_dataset/summary.json']
    manifest['_generator_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(); manifest['_config_sha256']=hashlib.sha256((OUT/'config.json').read_bytes()).hexdigest()
    (ASSETS/'asset_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Generated',len(notes),'asset groups')


if __name__=='__main__': main()
