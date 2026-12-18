"""Read-only Team 22 scoring. Redirect stdout to a new file if needed."""
import json, hashlib, pathlib, numpy as np
from doorbell_twin import Model
from team_audio import CLASSES, test_clip_list, get_test_clip
from team_motion import GESTURES, test_list, get_window
from features import features
from score_scene import score
def sha(f):
    return hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()
out = {'held_out':{}, 'scores':{}}
for role,labels,data,extract in [
    ('word',CLASSES,test_clip_list(22),lambda t:features(get_test_clip(22,t),16000,480,320,512,40,13)),
    ('gesture',GESTURES,test_list(22),lambda w:get_window(22,w,test=True))]:
    f='model_'+role+'.npz'
    net=Model(f)
    pairs=[[label,labels[int(net(extract(t)).argmax())]] for t,label in data]
    out['held_out'][role]=dict(sha256=sha(f),correct=sum(a==b for a,b in pairs),total=len(pairs),truth_prediction=pairs)
for f in sorted(pathlib.Path('.').glob('run_22*.json')):
    d=json.loads(f.read_text())
    if not d['valid'] or d['seconds']!=300 or d['speed']!=1: continue
    sc=d['scene']['file']
    assert sha(sc)[:12]==d['scene']['sha256_12']
    out['scores'][str(f)]=score(d,json.load(open(sc[:-4]+'_truth.json')))
import re
for role in ['word','gesture']:
    header=pathlib.Path('doorbell_system/'+role+'_model.h').read_text()
    data=np.load('model_'+role+'.npz')
    for layer in range(3):
        for field,key in [('W','Wq'),('B','bq')]:
            body=re.search(r'_L%d_%s\[\d+\] = \{([^}]+)'%(layer,field),header)[1]
            np.testing.assert_array_equal(np.fromstring(body,sep=',',dtype=np.int32),data[key+str(layer)].ravel())
    out['held_out'][role]['header_weights_biases_match']=True
import requests,sys,statistics as stats,math
name=sys.argv[1]
d=json.load(open('run_22_'+name+'.json'))
log=json.load(open(name+'_log.json'))
assert d['valid'] and not d['problems'] and not d['hub_problems'] and d['seconds']==300 and d['speed']==1
assert d['settings']==json.load(open('run_22_sram_simd.json'))['settings']
assert all(d['info'][k+'_place']=='sram' and d['info'][k+'_kernel']=='simd' for k in ('word','gesture'))
assert not d['laptop']['resyncs'] and not d['laptop']['frames_dropped_from_board']
n=held=urgent=0
dnd=False
pred={}
status=json.load(open('scene_22_truth.json'))['status']
for a,r,h in zip(d['actions'],d['hub_replies'],log['log'],strict=True):
    for key in ['action','t']:
        assert a[key]==h[key]==r[key]
    act=a['action']
    if act=='visitor': n+=1
    if act=='dnd': dnd=not dnd
    hold=dnd and act in ['ring','message']
    held+=hold
    urgent+=dnd and act=='urgent'
    assert r['dnd']==dnd and r['notified']==(not hold and act!='dnd')
    if hold: assert act+' is held' in r['reply']
    assert r['reply']==h['reply'] and r['reply_source']=='template'
    assert r['battery_source']=='A1 server http://127.0.0.1:8001'
    if n not in pred:
        pred[n]=requests.post('http://127.0.0.1:8001/predict',json=dict(status,rings_per_day=n),timeout=5).json()['days_left']
    assert math.isfinite(pred[n]) and round(pred[n],1)==r['days_left']==h['days_left']
assert n==log['visitors'] and held==log['held'] and dnd==log['dnd']
out['physical']=dict(tag=name,visitors=n,held=held,urgent_during_dnd=urgent,predictions=pred,mean_ms=stats.mean(x['from_board_ms'] for x in d['hub_replies']),max_ms=max(x['from_board_ms'] for x in d['hub_replies']))
out['sha256']={str(f):sha(f) for pattern in ['run*.json','board_check.json','doorbell_system/*.*','hub/*.py',name+'*','scene_22*','team22_live_18dec.py','hub_simulated_api_test_reviewed.json'] for f in pathlib.Path('.').glob(pattern)}
with open(name+'_audit.json','x') as f: json.dump(out,f,indent=2)
print(out['physical'])
