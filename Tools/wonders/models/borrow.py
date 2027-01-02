# Borrowed sculptures and rocks from Poly Haven (CC0), into models/. python3 borrow.py NAME...
import json, os, subprocess, sys; os.makedirs('models', exist_ok=True); os.chdir('models')
from concurrent.futures import ThreadPoolExecutor
def g(u,o=None): return subprocess.run(['curl','-sfL','--retry','3',u]+(['-o',o] if o else []),capture_output=True,text=not o).stdout
def one(m):
    d=json.loads(g('https://api.polyhaven.com/files/'+m))['gltf']['1k']['gltf']; os.makedirs(m+'/textures',exist_ok=True); g(d['url'],f'{m}/{m}.gltf')
    for k,x in d['include'].items(): g(x['url'],f'{m}/{k}')
    return m,sum(os.path.getsize(os.path.join(r,f)) for r,_,fs in os.walk(m) for f in fs)//1024
for r in ThreadPoolExecutor(8).map(one,sys.argv[1:]): print(*r,'KB')
