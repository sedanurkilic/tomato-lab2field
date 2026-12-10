"""Durable label-blind frozen V2 semantic generation for the frozen external cohort.

Default mode is offline replay. --execute may make paid API calls. Unknown,
transport, incomplete and model-mismatch outcomes fail closed and are not retried.
"""
import argparse,fcntl,hashlib,json,os
from pathlib import Path
import run_pv_v2_full_semantic_coverage as frozen
import run_pv_vlm_description_structured_pilot as v2
from prepare_plantdoc_external import ROOT,OUT,sha

COHORT=OUT/'cohort.jsonl'; CONFIG=OUT/'frozen_config.json'; JOURNAL=OUT/'semantic_attempts.jsonl'; GENERATION_PROTOCOL=OUT/'semantic_generation_manifest.json'


def replay(cohort,events,protocol):
    state={r['source_image_id']:[] for r in cohort}; neutral={r['source_image_id']:r['neutral_id'] for r in cohort}
    if len(state)!=len(cohort) or len(set(neutral.values()))!=len(cohort): raise ValueError('Duplicate identities')
    for event in events:
        source=event['source_image_id']; n=event['attempt']; kind=event['event']
        if source not in state or event['neutral_id']!=neutral[source] or event['protocol_sha256']!=protocol: raise ValueError('Event identity mismatch')
        attempts=state[source]
        if kind=='reserved':
            if n!=len(attempts)+1 or n>3 or len(event.get('request_sha256',''))!=64: raise ValueError('Bad reservation')
            if attempts and (not attempts[-1].get('validation') or attempts[-1]['validation']['validation_pass']): raise ValueError('Unauthorized retry')
            attempts.append({'reserved':event})
        else:
            if not attempts or n!=len(attempts): raise ValueError('Unreserved event')
            cur=attempts[-1]
            if kind not in ('response','validation','transport_error') or kind in cur: raise ValueError('Duplicate or unknown event')
            if kind in ('response','transport_error'):
                if 'response' in cur or 'transport_error' in cur: raise ValueError('Conflicting outcome')
                cur[kind]=event
            else:
                response=cur.get('response',{})
                if response.get('model_version')!=frozen.SNAPSHOT or response.get('completed') is not True: raise ValueError('Invalid response for validation')
                validation=v2.parse_and_validate(response['raw_response'])
                if event['validation']!=validation: raise ValueError('Validation mismatch')
                cur['validation']=validation
    return state


def read_events():
    if not JOURNAL.exists(): return []
    raw=JOURNAL.read_bytes()
    if raw and not raw.endswith(b'\n'): raise ValueError('Torn journal; manual reconciliation needed')
    return [json.loads(x) for x in raw.splitlines()]


def append(event):
    OUT.mkdir(parents=True,exist_ok=True)
    with JOURNAL.open('a') as f:
        f.write(json.dumps(event,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n'); f.flush(); os.fsync(f.fileno())
    frozen.sync_directory(OUT)


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--execute',action='store_true'); args=parser.parse_args()
    config=json.loads(CONFIG.read_text()); cohort=[json.loads(line) for line in COHORT.read_text().splitlines()]
    if sha(COHORT)!=config['cohort_sha256'] or len(cohort)!=603: raise ValueError('Cohort changed')
    for entry in config['dependencies'].values():
        if sha(ROOT/entry['path'])!=entry['sha256']: raise ValueError('Frozen dependency changed')
    manifest=json.loads(GENERATION_PROTOCOL.read_text())
    if manifest['config_sha256']!=sha(CONFIG) or manifest['cohort_sha256']!=sha(COHORT) or manifest['runner_sha256']!=sha(Path(__file__)):
        raise ValueError('Frozen generation manifest mismatch')
    frozen.check_dependencies()
    protocol=sha(CONFIG); ids={r['source_image_id']:r for r in cohort}
    lock=OUT/'semantic_generation.lock'
    with lock.open('a') as lockfile:
        fcntl.flock(lockfile.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        state=replay(cohort,read_events(),protocol)
        if not args.execute:
            print('records',len(cohort),'reservations',sum(map(len,state.values())),'valid',sum(bool(a and a[-1].get('validation',{}).get('validation_pass')) for a in state.values())); return
        if not os.environ.get('OPENAI_API_KEY','').strip(): raise RuntimeError('OPENAI_API_KEY absent; no requests sent')
        # Resolve already-persisted exact responses first; stop at all other ambiguous outcomes.
        for r in cohort:
            attempts=state[r['source_image_id']]
            if not attempts: continue
            last=attempts[-1]
            if 'validation' in last: continue
            response=last.get('response')
            if response and response.get('model_version')==frozen.SNAPSHOT and response.get('completed') is True:
                validation=v2.parse_and_validate(response['raw_response'])
                append(dict(event='validation',source_image_id=r['source_image_id'],neutral_id=r['neutral_id'],attempt=len(attempts),protocol_sha256=protocol,validation=validation)); last['validation']=validation
            else: raise RuntimeError('Unknown or nonretryable prior outcome; manual reconciliation required')
        from openai import OpenAI
        prompt=v2.PROMPT.read_text()
        # The request builder accepts only prompt, neutral ID and cleaned bytes, never labels or paths.
        with OpenAI(base_url='https://api.openai.com/v1',max_retries=0,timeout=60.0) as client:
            if client.models.retrieve(frozen.SNAPSHOT).id!=frozen.SNAPSHOT: raise RuntimeError('Requested snapshot unavailable')
            for r in cohort:
                attempts=state[r['source_image_id']]
                while not (attempts and attempts[-1].get('validation',{}).get('validation_pass')) and len(attempts)<3:
                    if sha(Path(__file__))!=manifest['runner_sha256']: raise ValueError('Runner changed during generation')
                    path=ROOT/r['image_path']
                    if sha(path)!=r['image_sha256']: raise ValueError('Image changed')
                    image,original,sent=v2.encode_image(path)
                    request=frozen.make_request(prompt,r['neutral_id'],image)
                    number=len(attempts)+1
                    reservation=dict(event='reserved',source_image_id=r['source_image_id'],neutral_id=r['neutral_id'],attempt=number,protocol_sha256=protocol,request_sha256=frozen.hash_json(request),runner_sha256=sha(Path(__file__)),original_size=original,sent_size=sent)
                    append(reservation); attempts.append({'reserved':reservation})
                    try: response=client.responses.create(**request)
                    except Exception as e:
                        append(dict(event='transport_error',source_image_id=r['source_image_id'],neutral_id=r['neutral_id'],attempt=number,protocol_sha256=protocol,error_type=type(e).__name__,http_status=getattr(e,'status_code',None)))
                        raise RuntimeError('API error; automatic retry prohibited') from None
                    event=dict(event='response',source_image_id=r['source_image_id'],neutral_id=r['neutral_id'],attempt=number,protocol_sha256=protocol,model_version=response.model,completed=response.status=='completed',response_id=response.id,raw_response=response.output_text or '')
                    append(event); attempts[-1]['response']=event
                    if event['model_version']!=frozen.SNAPSHOT or not event['completed']: raise RuntimeError('Model mismatch or incomplete response; no retry')
                    validation=v2.parse_and_validate(event['raw_response'])
                    append(dict(event='validation',source_image_id=r['source_image_id'],neutral_id=r['neutral_id'],attempt=number,protocol_sha256=protocol,validation=validation)); attempts[-1]['validation']=validation
                print('processed',r['neutral_id'],'valid',bool(attempts and attempts[-1].get('validation',{}).get('validation_pass')),flush=True)
    

if __name__=='__main__': main()
