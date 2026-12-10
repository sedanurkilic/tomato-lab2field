"""Build final frozen thesis evidence package from existing result artifacts only."""
import csv,hashlib,json
from collections import Counter,defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RESULTS=ROOT/'docs/experiment_results'
OUT=RESULTS/'final_thesis_evidence_v1'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def mean_sd(x):
    import numpy as np
    if len(x)<2: raise ValueError('Sample SD requires at least two values')
    return float(np.mean(x)),float(np.std(x,ddof=1))


def partition_counts(included,excluded):
    ids=[r['source_image_id'] for r in included]; ex=[r['source_image_id'] for r in excluded]
    if len(ids)!=len(set(ids)) or len(ex)!=len(set(ex)) or set(ids)&set(ex): raise ValueError('Cohort duplicate or overlap')
    result=defaultdict(lambda:dict(total=0,included=0,excluded=0))
    for name,rows in [('included',included),('excluded',excluded)]:
        for r in rows:
            result[r['split']][name]+=1; result[r['split']]['total']+=1
    return dict(result)


def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    import numpy as np
    pvdir=RESULTS/'pv_matched_abc_v1'; ctrldir=RESULTS/'pv_matched_controls_v1'; exactdir=RESULTS/'pv_matched_exact_controls_v1'; pddir=RESULTS/'plantdoc_external_frozen_v1'; cohortdir=RESULTS/'pv_v2_matched_semantic_dataset'
    sources={'pv_results':pvdir/'summary.json','pv_config':pvdir/'config.json','controls':ctrldir/'summary.json','control_config':ctrldir/'config.json','exact_controls':exactdir/'summary.json','exact_config':exactdir/'config.json','pd_results':pddir/'evaluation_summary.json','pd_verification':pddir/'evaluation_verification.json','pd_config':pddir/'frozen_config.json','pd_coverage':pddir/'semantic_coverage_status.json','pd_semantic_verification':pddir/'semantic_verification.json','pv_coverage':cohortdir/'summary.json','pv_matched':cohortdir/'matched_records.jsonl','pv_excluded':cohortdir/'excluded_records.jsonl','pd_cohort':pddir/'cohort.jsonl','pd_semantic_meta':ROOT/'artifacts/plantdoc_external_frozen_v1/siglip_semantics.json','dino_provenance':RESULTS/'dinov2_pv_canonical/summary.json','pv_siglip':cohortdir/'siglip_extraction_summary.json','pd_dino':pddir/'dino_verification.json','pv_generation':RESULTS/'pv_v2_full_semantic_coverage/generation_manifest.json'}
    obj=lambda k:json.loads(sources[k].read_text())
    pv=obj('pv_results');ctrl=obj('controls');exact=obj('exact_controls');pd=obj('pd_results'); pvcov=obj('pv_coverage'); pdcov=obj('pd_coverage'); pdverify=obj('pd_verification'); pdsem=obj('pd_semantic_verification'); pdcfg=obj('pd_config'); dino=obj('dino_provenance'); sig=obj('pv_siglip')
    def jl(k): return [json.loads(x) for x in sources[k].read_text().splitlines()]
    pvinc=jl('pv_matched'); pvexc=jl('pv_excluded'); pdrows=jl('pd_cohort'); pdids=obj('pd_semantic_meta')['row_to_source_image_id']; pdset=set(pdids)
    pc=partition_counts(pvinc,pvexc)
    pdinc=[r for r in pdrows if r['source_image_id'] in pdset]; pdexc=[r for r in pdrows if r['source_image_id'] not in pdset]; dc=partition_counts(pdinc,pdexc)
    assert len(pvinc)==8096 and len(pvexc)==36 and len(pdinc)==599 and len(pdexc)==4
    assert {s:pc[s]['included'] for s in ('train','validation','test')}=={'train':5670,'validation':1219,'test':1207}
    assert pdverify['all_checkpoint_predictions_exact'] and pdverify['replayed_predictions']==18
    assert (pvcov['matched_records_sha256'],pd['semantic_sha256'],dino['tensor_sha256'],sig['output_sha256'])==('58e8da6bcf6cf73db1f7f1a05681d42dda24fd375787fa93764fd36a93c7f42d','63a811553ec151d0766e88aace442467bfdd1edb45c9854b80e4eab6a1970180','0cce93ea82f1584bc4b18c9c848170517db060fa9600b567672de830792060c8','36729f33302de7267e3cf2cf7a2fc21df2ebc99d6c250f9eca6127d5fa59e2c2')
    pres={(r['arm'],r['seed']):r for r in pv['results']+ctrl['results']+exact['results']}; dres={(r['arm'],r['seed']):r for r in pd['results']}; seeds=[42,0,1]; classes=pdcfg['class_order']; names={'A':'DINO linear','B':'Semantic linear','C':'Aligned fusion','D':'DINO nonlinear','E':'Semantic nonlinear','F':'Shuffled fusion','G':'Zero semantic','H':'Duplicated DINO'}; colors={'A':'#28517a','B':'#a56730','C':'#35734c','D':'#7191ae','E':'#d2a374','F':'#a34f4f','G':'#8e72a1','H':'#5e7272'}
    OUT.mkdir(parents=True,exist_ok=True)
    assets={}; config_keys=['pv_config','control_config','exact_config','pd_config']; config_refs=[{'path':str(sources[k].relative_to(ROOT)),'sha256':sha(sources[k])} for k in config_keys]
    def register(name,source_keys,caption,interpretation,limitation):
        assets[name]=dict(output_sha256=sha(OUT/name),source_artifacts=[{'path':str(sources[k].relative_to(ROOT)),'sha256':sha(sources[k])} for k in source_keys],generating_script='scripts/build_final_thesis_package.py',generating_script_sha256=sha(Path(__file__)),exact_config=config_refs,caption_draft=caption,interpretation_note=interpretation,limitation_note=limitation)
    def table(name,header,rows,keys,caption,interpretation,limitation):
        with (OUT/name).open('w',newline='') as f:
            w=csv.writer(f);w.writerow(header);w.writerows(rows)
        register(name,keys,caption,interpretation,limitation)
    def fmt(vals):
        m,s=mean_sd(vals);return f'{m:.4f} ± {s:.4f}'
    table('01_dataset_coverage.csv',['domain','split','total','valid_semantics','excluded'],[['PlantVillage',s,pc[s]['total'],pc[s]['included'],pc[s]['excluded']] for s in ('train','validation','test')]+[['PlantVillage','total',8132,8096,36],['PlantDoc','external test',603,599,4]],['pv_coverage','pv_matched','pv_excluded','pd_coverage','pd_cohort','pd_semantic_meta'],'Dataset and admissible semantic coverage by split.','The primary comparisons use the valid-semantics subsets.','Exclusions may not be missing at random; PlantDoc has prior project exposure.')
    table('02_pv_abc.csv',['arm','method','parameters','macro_f1_mean_sd','balanced_accuracy_mean_sd','accuracy_mean_sd'],[[a,names[a],pres[a,42]['trainable_parameters']]+[fmt([pres[a,s]['test'][k] for s in seeds]) for k in ('macro_f1','balanced_accuracy','accuracy')] for a in 'ABC'],['pv_results'],'Matched PlantVillage A/B/C test performance.','Fusion exceeds the linear visual probe on the matched source set.','Different head capacity and shared test images limit interpretation.')
    table('03_capacity_controls.csv',['arm','method','parameters','macro_f1_mean_sd','balanced_accuracy_mean_sd','accuracy_mean_sd'],[[a,names[a],pres[a,42]['trainable_parameters']]+[fmt([pres[a,s]['test'][k] for s in seeds]) for k in ('macro_f1','balanced_accuracy','accuracy')] for a in 'ABCDEFGH'],['pv_results','controls','exact_controls'],'Matched PlantVillage A–H capacity and modality controls.','H/G/F match the fusion architecture and parameter count.','G’s zero input makes second-branch input weights functionally inactive; seeds reuse test images.')
    table('04_pv_plantdoc_robustness.csv',['arm','method','PV_macro_f1_mean_sd','PlantDoc_macro_f1_mean_sd','PV_minus_PlantDoc_gap_mean_sd'],[[a,names[a],fmt([dres[a,s]['pv_matched_test_macro_f1'] for s in seeds]),fmt([dres[a,s]['plantdoc']['macro_f1'] for s in seeds]),fmt([dres[a,s]['pv_to_pd_macro_f1_gap'] for s in seeds])] for a in 'ABCHGF'],['pd_results'],'Matched PV and PlantDoc macro-F1 and paired domain gap.','C does not beat A on mean PlantDoc macro-F1 and has a larger mean gap.','B starts from much lower PV performance; a smaller gap alone does not establish robustness.')
    table('05_plantdoc_seed_results.csv',['arm','seed','plantdoc_macro_f1','plantdoc_balanced_accuracy','plantdoc_accuracy','pv_macro_f1','gap'],[[a,s,dres[a,s]['plantdoc']['macro_f1'],dres[a,s]['plantdoc']['balanced_accuracy'],dres[a,s]['plantdoc']['accuracy'],dres[a,s]['pv_matched_test_macro_f1'],dres[a,s]['pv_to_pd_macro_f1_gap']] for a in 'ABCHGF' for s in seeds],['pd_results'],'PlantDoc metrics and PV gap for each selected checkpoint.','All compared arms use the same 599 target IDs.','Seeds are not independent target samples.')
    table('06_per_class_pv_plantdoc.csv',['arm','class','PV_recall_mean_sd','PV_F1_mean_sd','PlantDoc_recall_mean_sd','PlantDoc_F1_mean_sd'],[[a,c]+[fmt([pres[a,s]['test'][k][i] for s in seeds]) for k in ('per_class_recall','per_class_f1')]+[fmt([dres[a,s]['plantdoc'][k][i] for s in seeds]) for k in ('per_class_recall','per_class_f1')] for a in 'ABCHGF' for i,c in enumerate(classes)],['pv_results','controls','exact_controls','pd_results'],'Per-class source and target recall and F1.','Effects vary substantially across classes.','Domain class distributions differ; seed estimates share examples.')
    counts=[]
    for domain,inc,exc in [('PlantVillage',pvinc,pvexc),('PlantDoc',pdinc,pdexc)]:
        for c in classes:
            n=sum(r.get('class',r.get('class_name'))==c for r in inc); x=sum(r.get('class',r.get('class_name'))==c for r in exc);counts.append([domain,c,n+x,n,x])
    table('07_semantic_exclusions.csv',['domain','class','total','valid','excluded'],counts,['pv_matched','pv_excluded','pd_cohort','pd_semantic_meta'],'Semantic coverage and exclusions by domain and class.','Both domains include only frozen-validator passes in matched evaluation.','The missingness process may be nonrandom; validation does not verify visual grounding.')
    pvgen=obj('pv_generation'); prov=[['DINO encoder',dino['model'],dino['revision'],'pretrained weights',dino['checkpoint_files_sha256']['model.safetensors']],['PV DINO tensor',dino['tensor_path'],'8132 × 768 float32','tensor file',dino['tensor_sha256']],['PlantDoc DINO tensor',obj('pd_dino')['tensor'],'603 × 768 float32','tensor file',obj('pd_dino')['sha256']],['Semantic VLM',pdcfg['semantic']['model'],'frozen structured V2 prompt','prompt text',pvgen['policy']['prompt_sha256']],['Semantic encoder',sig['model'],sig['revision'],'lossless encoding helper script',sig['helper_sha256']],['PV SigLIP tensor',sig['output_path'],'8096 × 768 float32','tensor file',sig['output_sha256']],['PlantDoc SigLIP tensor','artifacts/plantdoc_external_frozen_v1/siglip_semantics.pt','599 × 768 float32','tensor file',pd['semantic_sha256']]]
    table('08_model_feature_provenance.csv',['item','identity_or_path','revision_or_description','sha256_subject','sha256'],prov,['dino_provenance','pv_siglip','pd_dino','pd_results','pd_config','pv_generation'],'Frozen model and feature provenance.','Both domains use the canonical frozen DINO and semantic encoding choices.','Hashes identify the indicated files; generated text grounding is not independently verified.')
    plt.rcParams.update({'font.size':8,'axes.titlesize':9,'axes.labelsize':8,'xtick.labelsize':7,'ytick.labelsize':7,'svg.fonttype':'none','pdf.fonttype':42})
    def save(fig,name,keys,caption,interpretation,limitation):
        for ext in ('png','svg'):
            path=name+'.'+ext;fig.savefig(OUT/path,dpi=300 if ext=='png' else None,bbox_inches='tight');register(path,keys,caption,interpretation,limitation)
        plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,2.3));ax.set_xlim(0,10);ax.set_ylim(0,3);ax.axis('off')
    boxes=[(0.1,1.0,1.4,.8,'Leaf image'),(1.9,1.7,1.75,.85,'Frozen DINOv2\nCLS features'),(1.9,.35,1.75,.85,'V2 morphology\n→ frozen SigLIP'),(4.1,1.0,1.6,.85,'A/B/C +\ncontrols'),(6.2,1.0,1.6,.85,'PV train/val\n+ matched test'),(8.2,1.0,1.65,.85,'PlantDoc\nfrozen test')]
    for x,y,w,h,label in boxes:
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.04',facecolor='white',edgecolor='#28517a',linewidth=1));ax.text(x+w/2,y+h/2,label,ha='center',va='center',fontsize=8)
    for start,end in [((1.5,1.4),(1.9,2.1)),((1.5,1.4),(1.9,.77)),((3.65,2.1),(4.1,1.45)),((3.65,.77),(4.1,1.45)),((5.7,1.42),(6.2,1.42)),((7.8,1.42),(8.2,1.42))]:ax.annotate('',xy=end,xytext=start,arrowprops=dict(arrowstyle='->',lw=.9,color='#333333'))
    ax.text(5,.05,'PV validation selects checkpoints; target labels are excluded from semantic generation.',ha='center',fontsize=7)
    save(fig,'01_experimental_pipeline',['pv_config','pd_config'],'Frozen source development and external evaluation pipeline.','Target evaluation follows source checkpoint selection.','PlantDoc has prior project exposure; generated descriptions are not independently grounded.')
    def bars(name,arms,extract,keys,caption,interpretation,limitation,ylabel,ylim=None):
        fig,ax=plt.subplots(figsize=(6.8 if len(arms)>4 else 3.5,2.8))
        for i,a in enumerate(arms):
            vals=[extract(a,s) for s in seeds];m,sd=mean_sd(vals);ax.bar(i,m,color=colors[a],width=.65);ax.errorbar(i,m,yerr=sd,fmt='none',ecolor='black',capsize=2);ax.scatter(i+np.array([-.12,0,.12]),vals,s=11,c='black',zorder=3)
        ax.axhline(0,color='black',lw=.5);ax.set(xticks=range(len(arms)),xticklabels=[names[a].replace(' ','\n') for a in arms],ylabel=ylabel)
        if ylim:ax.set_ylim(*ylim)
        fig.tight_layout();save(fig,name,keys,caption,interpretation,limitation)
    common='Seed observations reuse the same test images; no significance claim.'
    bars('02_pv_abc','ABC',lambda a,s:pres[a,s]['test']['macro_f1'],['pv_results'],'Matched PV test macro-F1.','C exceeds A for each seed under the frozen training protocol.','Head capacity differs. '+common,'PV test macro-F1',(0,1))
    bars('03_capacity_controls','ABCDEFGH',lambda a,s:pres[a,s]['test']['macro_f1'],['pv_results','controls','exact_controls'],'PV A–H capacity and modality controls.','Exact-architecture H/G narrow or remove the apparent advantage.','The G zero-input branch has functionally inactive input weights. '+common,'PV test macro-F1',(0,1))
    bars('04_domain_gap','ABCHGF',lambda a,s:dres[a,s]['pv_to_pd_macro_f1_gap'],['pd_results'],'Matched PV minus PlantDoc macro-F1 gap.','C has a larger mean gap than A.','B starts from lower source performance; a smaller gap is not by itself robustness. '+common,'PV − PlantDoc macro-F1')
    bars('05_plantdoc_abc','ABC',lambda a,s:dres[a,s]['plantdoc']['macro_f1'],['pd_results'],'Matched PlantDoc A/B/C macro-F1.','C is below A on average and above A in one seed.','PlantDoc has prior project exposure. '+common,'PlantDoc macro-F1',(0,1))
    bars('06_plantdoc_controls','CHGF',lambda a,s:dres[a,s]['plantdoc']['macro_f1'],['pd_results'],'Matched PlantDoc exact-capacity controls.','C exceeds H/G/F in each reported seed.','One semantic shuffle per F seed; no causal proof. '+common,'PlantDoc macro-F1',(0,1))
    arr=np.array([[np.mean([dres[a,s]['plantdoc']['per_class_recall'][i]-pres[a,s]['test']['per_class_recall'][i] for s in seeds]) for i in range(6)] for a in 'ABC']);fig,ax=plt.subplots(figsize=(6.6,2.3));im=ax.imshow(arr,vmin=-1,vmax=1,cmap='RdBu',aspect='auto');ax.set(yticks=range(3),yticklabels=[names[a] for a in 'ABC'],xticks=range(6),xticklabels=['Bacterial\nspot','Early\nblight','Late\nblight','Leaf\nmold','Septoria','Mosaic\nvirus']);
    for i in range(3):
        for j in range(6):ax.text(j,i,f'{arr[i,j]:+.2f}',ha='center',va='center',fontsize=7,color='white' if abs(arr[i,j])>.65 else 'black')
    fig.colorbar(im,ax=ax,label='PlantDoc − PV recall',shrink=.8);fig.tight_layout();save(fig,'07_per_class_recall_change',['pv_results','pd_results'],'Per-class PlantDoc minus PV recall change for A/B/C.','The field-domain change differs across classes.','Domains have different image and class distributions; paired seed averages reuse images.')
    fig,axs=plt.subplots(1,3,figsize=(7,2.3),constrained_layout=True);short=['BS','EB','LB','LM','SP','MV']
    for ax,a in zip(axs,'ABC'):
        m=np.sum([dres[a,s]['plantdoc']['confusion_matrix'] for s in seeds],axis=0);den=m.sum(axis=1,keepdims=True);rate=np.divide(m,den,out=np.zeros_like(m,dtype=float),where=den!=0);im=ax.imshow(rate,vmin=0,vmax=1,cmap='Blues');ax.set(title=names[a],xticks=range(6),yticks=range(6),xticklabels=short,yticklabels=short,xlabel='Predicted',ylabel='True')
        for i in range(6):
            for j in range(6):ax.text(j,i,f'{rate[i,j]:.2f}',ha='center',va='center',fontsize=5,color='white' if rate[i,j]>.55 else 'black')
    fig.colorbar(im,ax=axs,shrink=.75,label='Pooled row fraction');save(fig,'08_plantdoc_confusion',['pd_results'],'Row-normalized PlantDoc confusion counts pooled over three seeds.','Values are within-true-class fractions.','Every test image is repeated for each seed; pooled counts are not independent observations.')
    fig,ax=plt.subplots(figsize=(6,2.5));ax.set_xlim(0,10);ax.set_ylim(0,4);ax.axis('off')
    for y,title,total,valid in [(2.65,'PlantVillage',8132,8096),(0.9,'PlantDoc',603,599)]:
        for x,yy,w,h,label,color in [(0.1,y,2.5,.7,f'{title}\n{total:,} total','#28517a'),(5.7,y+.42,3.1,.7,f'{valid:,} valid / matched','#28517a'),(5.7,y-.42,3.1,.7,f'{total-valid} excluded','#a56730')]:
            ax.add_patch(FancyBboxPatch((x,yy),w,h,boxstyle='round,pad=0.04',facecolor='white',edgecolor=color,linewidth=1));ax.text(x+w/2,yy+h/2,label,ha='center',va='center',fontsize=8)
        for end in [(5.7,y+.77),(5.7,y-.07)]:ax.annotate('',xy=end,xytext=(2.6,y+.35),arrowprops=dict(arrowstyle='->',lw=.8,color='#333333'))
    save(fig,'09_semantic_coverage_flow',['pv_coverage','pd_coverage'],'Semantic coverage and exclusions in each domain.','Matched comparisons use validated semantic records only.','Exclusions may not be random and validator success is not independent grounding.')
    final=dict(status='frozen_primary_evidence',primary_question='Does image-specific semantic morphology reduce the PlantVillage-to-PlantDoc gap versus frozen DINO-only?',primary_conclusion='The investigated aligned fusion did not improve overall lab-to-field robustness relative to the DINO-only baseline.',distillation='Not scientifically justified on current evidence; no distillation performed.',counts=dict(pv_total=8132,pv_matched=8096,pv_excluded=36,pv_split={'train':5670,'validation':1219,'test':1207},plantdoc_total=603,plantdoc_matched=599,plantdoc_excluded=4),aggregates=pd['aggregates'],limitations=['Historical PlantDoc exposure in earlier visual baselines and domain-shift diagnostics.','Three seeds reuse one target set; no significance claim.','Semantic exclusions may be nonrandom.','Descriptions are not independently verified as visually grounded.','One target semantic shuffle per seed.','Field labels and domain distributions may differ from laboratory data.'],future_work='A separately specified study may investigate visual grounding, class-specific failures, and independent external validation; none was tested or tuned here.',source_artifact_hashes={k:sha(v) for k,v in sources.items()})
    (OUT/'final_study_summary.json').write_text(json.dumps(final,indent=2,allow_nan=False)+'\n')
    text='''# Frozen thesis evidence summary\n\nThe investigated aligned DINOv2 + image-specific morphology fusion did not improve overall PlantVillage-to-PlantDoc robustness relative to the DINO-only linear baseline. Matched PlantDoc macro-F1 was 0.2850 ± 0.0160 for DINO-only, 0.2986 ± 0.0034 for semantic-only, and 0.2720 ± 0.0143 for fusion; the paired PV-to-PlantDoc gaps were 0.6947 ± 0.0212, 0.1371 ± 0.0026, and 0.7222 ± 0.0187, respectively. Semantic-only starts from substantially lower PV performance, so its smaller gap is not proof of superior robustness.\n\nSemantic-only embeddings retained uneven field-domain class information. The fusion improvement over DINO-only seen on PV did not persist on average in PlantDoc. Fusion exceeded H, G and F target controls in all three seeds, but not the original DINO baseline overall; this is suggestive relative to controls, not proof of causal, visually grounded semantic contribution. Early-blight recall improved under fusion relative to DINO-only, while septoria and leaf-mold recall declined.\n\nDistillation is not scientifically justified by the current evidence because the teacher did not demonstrate improved overall field robustness over DINO-only. PlantDoc had prior exposure through visual baselines and domain-shift diagnostics, although it was not used to tune the current semantic/fusion pipeline. Three seeds reuse the same target images; semantic exclusions may be nonrandom, generated descriptions have not been independently verified for visual grounding, and one shuffled assignment was used per seed. No statistical significance or causal claim is made.\n\nFuture work, if separately specified, may investigate image grounding, class-specific failure mechanisms, and independent external validation. None was tested or tuned here.\n'''
    (OUT/'final_scientific_summary.md').write_text(text)
    manifest={'package':'final_thesis_evidence_v1','generator':'scripts/build_final_thesis_package.py','generator_sha256':sha(Path(__file__)),'source_artifacts':{k:{'path':str(v.relative_to(ROOT)),'sha256':sha(v)} for k,v in sources.items()},'exact_configs':config_refs,'assets':assets,'summary_paths':['final_study_summary.json','final_scientific_summary.md']}
    (OUT/'asset_manifest.json').write_text(json.dumps(manifest,indent=2,allow_nan=False)+'\n')
    print('Generated',len(assets),'table/figure files from frozen result artifacts')


if __name__=='__main__':main()
