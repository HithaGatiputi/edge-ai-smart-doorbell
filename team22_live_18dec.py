"""Team 22: keep one USB connection for placement, verification and playback."""
import sys, uuid, json, requests, traceback, contextlib
import play_scene
from board_link import Board

port, day = sys.argv[1], int(sys.argv[2])
tag = f'hub_day{day}_live_' + uuid.uuid4().hex[:10]
hub = 'http://127.0.0.1:8000'
ref = json.load(open('run_22_sram_simd.json'))
class Tee:
    def write(self, s):
        sys.__stdout__.write(s)
        return log.write(s)
    def flush(self):
        log.flush()
        sys.__stdout__.flush()

def configured(port):
    b = Board(port)
    i = b.info()
    print('Initial', i)
    keys = ['word_model','gesture_model','word_bytes','gesture_bytes','espnn','cpu_mhz']
    if any(i[k] != ref['info'][k] for k in keys):
        raise RuntimeError('Unexpected board or model')
    for cmd in ['PLACE word sram','PLACE gesture sram','KERNEL word simd','KERNEL gesture simd','SET '+ref['settings'].split(' ',1)[1]]:
        r = b.cmd(cmd)
        print(cmd,r)
        if not r.startswith('OK'):
            raise RuntimeError(r)
    i, s = b.info(), b.cmd('GET')
    print('Verified',i,s)
    if s != ref['settings'] or any(i[k]!=ref['info'][k] for k in ['word_place','gesture_place','word_kernel','gesture_kernel']):
        raise RuntimeError('Frozen settings mismatch')
    return b

def snapshot(suffix):
    with open(tag+suffix+'.json','x') as f:
        json.dump(requests.get(hub+'/log',timeout=5).json(),f,indent=2)

with open(tag+'.txt','x',encoding='utf8',buffering=1) as log, contextlib.redirect_stdout(Tee()), contextlib.redirect_stderr(Tee()):
    try:
        print(tag,port,day)
        for url in [hub,'http://127.0.0.1:8001']:
            h=requests.get(url+'/health',timeout=5).json()
            print(h)
            if h.get('team')!=22 or (url==hub and h['a1']!='http://127.0.0.1:8001'):
                raise RuntimeError(h)
        snapshot('_prior')
        play_scene.Board=configured
        sys.argv=['play_scene.py','--team','22','--day',str(day),'--port',port,'--hub',hub,'--tag',tag,'--pace-usb']
        print(*sys.argv)
        play_scene.main()
    except BaseException:
        traceback.print_exc()
        raise
    finally:
        snapshot('_log')
