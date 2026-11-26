import json, sys, os
from pathlib import Path

ROOT = Path(r"C:\Users\psand\Desktop\Sports RocketGT")

def walk(obj, prefix="", depth=0, maxdepth=3, out=None):
    if out is None: out=[]
    if depth > maxdepth: return out
    if isinstance(obj, dict):
        for k,v in obj.items():
            p = f"{prefix}.{k}" if prefix else k
            if isinstance(v,(dict,list)):
                t = type(v).__name__
                n = len(v)
                out.append(f"{p} :: {t}[{n}]")
                if isinstance(v,dict): walk(v,p,depth+1,maxdepth,out)
                elif v and isinstance(v[0],dict) and depth+1<=maxdepth:
                    # summarize list of dicts: keys of first
                    out.append(f"{p}[0].keys = {sorted(v[0].keys())}")
            else:
                s=str(v)
                if len(s)>110: s=s[:110]+'...'
                out.append(f"{p} = {s!r}")
    return out

files = sys.argv[1:]
for f in files:
    p = Path(f) if os.path.isabs(f) else ROOT/f
    print("="*100)
    print("FILE:", p, "size", p.stat().st_size if p.exists() else "MISSING")
    if not p.exists(): continue
    try:
        d=json.loads(p.read_text(encoding='utf-8-sig'))
    except Exception as e:
        print("NOT JSON:", e); 
        txt=p.read_text(encoding='utf-8-sig',errors='replace')
        print(txt[:3000]); continue
    for line in walk(d, maxdepth=2):
        print(line)
