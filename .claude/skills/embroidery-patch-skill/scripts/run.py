"""Run a patch pipeline end to end.
python run.py SRC --out OUT --work WORK [--refs DIR] [--from N] [--install]
SRC is a template folder (or an edited copy of one) holding steps.json. --from 3 restarts at step 3 after a tweak."""
import argparse,glob,json,os,subprocess,sys
from pathlib import Path
a=argparse.ArgumentParser(); a.add_argument('src',type=Path); a.add_argument('--out',type=Path,required=True); a.add_argument('--work',type=Path,required=True)
a.add_argument('--refs',type=Path); a.add_argument('--from',dest='first',type=int,default=1); a.add_argument('--install',action='store_true',help='put missing Python packages in WORK/pylib'); a=a.parse_args()
src,out,work=(p.resolve() for p in (a.src,a.out,a.work)); refs=(a.refs or src/'refs').resolve()
for d in ('meshes','textures','previews','source'): (out/d).mkdir(parents=True,exist_ok=True)
work.mkdir(parents=True,exist_ok=True); lib=work/'pylib'
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=os.pathsep.join(filter(None,[str(lib),os.environ.get('PYTHONPATH')])))
need=[p for m,p in (('numpy','numpy'),('scipy','scipy'),('cv2','opencv-python-headless')) if subprocess.run([sys.executable,'-c','import '+m],env=env,capture_output=True).returncode]
if need:
    if not a.install: sys.exit(f"Missing Python packages: {', '.join(need)}. Re-run with --install to put them in {lib} (system Python is left alone).")
    subprocess.run([sys.executable,'-m','pip','install','-q','--no-deps','--target',str(lib),*need],check=True)
def blender():
    if os.environ.get('BLENDER'): return os.environ['BLENDER']
    root=r'C:\Program Files\Blender Foundation\Blender '; c=[root+'4.2\\blender.exe',*sorted(glob.glob(root+'[4-9]*\\blender.exe'),reverse=True),'/Applications/Blender.app/Contents/MacOS/Blender','/usr/bin/blender']
    return next((p for p in c if os.path.exists(p)),None) or sys.exit('Blender not found: set the BLENDER environment variable to its executable.')
def go(cmd,name):
    print('==',name,flush=True); r=subprocess.run(cmd,env=env,capture_output=True,text=True,errors='replace'); log=r.stdout+r.stderr; (work/(Path(name).stem+'.log')).write_text(log,encoding='utf8')
    if r.returncode: sys.exit(log[-3000:]+f'\nFAILED: {name}')
    for l in log.splitlines():
        if l.startswith(('TRIS','HIGH','CHECK','UV ','ALL','IMPORTED','tris','ao','baked','cpu','FAIL','PASS')): print('  ',l[:400])
B=blender(); steps=json.loads((src/'steps.json').read_text())
for n,(kind,script,*args) in enumerate(steps,1):
    if n<a.first or kind=='check': continue
    f=lambda s:s.format(refs=refs,work=work,out=out); args=[f(x) for x in args]; s=str(src/script)
    if kind=='python': go([sys.executable,s,*args],script)
    else: go([B,'-b',*([f(kind[8:])] if ':' in kind else []),'--python-exit-code','1','--python',s,'--',*args],script)
go([B,'-b','--python-exit-code','1','--python',str(Path(__file__).with_name('check.py')),'--',str(out),*[s[1] for s in steps if s[0]=='check']],'check.py')
for p in (out/'source').glob('*.blend1'): p.unlink()
