"""Compare each frame of the Cangjie trace to exact integer rotations in 3D."""
import json,re,hashlib
from pathlib import Path
base=Path(__file__).resolve().parents[1]
def read():
    lines=(base/'tests/cube.out').read_text().splitlines()
    trace={}
    for line in lines[12:]:
        if line.startswith('BEGIN '):
            key=line.split()[1]
            trace[key]=[]
        else:
            a,*arr=line.split()
            assert a==('=' if not trace[key] else key[(len(trace[key])-1)%len(key)])
            trace[key].append(list(map(int,arr)))
    return lines[:12],trace
def positions():
    pos=[]
    for f in range(6):
        for i in range(3):
            for j in range(3):
                a,b=j-1,1-i
                pos.append([(a,b,2),(2,b,-a),(a,2,-b),(a,-b,-2),(-2,b,a),(a,-2,b)][f])
    return pos
def move(q,c):
    x,y,z=q
    if c=='F' and z>0:return y,-x,z
    if c=='f' and z>0:return -y,x,z
    if c=='R' and x>0:return x,z,-y
    if c=='r' and x>0:return x,-z,y
    return q
def cycles(p):
    result=[];done=set()
    for i in p:
        if i in done:continue
        seq=[]
        while i not in done:
            seq.append(i); done.add(i);i=p.index(i)
        result.append(seq)
    return sorted(result,key=lambda x:(len(x),x[0]))
def digest(lines):return hashlib.sha256(bytes(sum(lines,[]))).hexdigest()
if __name__=='__main__':
    out,tr=read()
    assert out==['4','FFRR','FR','FRfr: false','FRrf: true','6','105','FFR: 30','1','Invalid','false','true']
    assert (base/'tests/hello.out').read_text().strip()=='Cube: 54'
    assert (base/'tests/grid.out').read_text().splitlines()==['(0, 1)']+[f'{i},{j} -> {j},{2-i}' for i in range(3) for j in range(3)]
    for name,want in {'counter':['1/4'],'list':['F','2'],'index':list('123456789'),'twice':['(1, 2)'],'cell':['(1, 0)','(0, 1)']}.items():
        assert (base/f'tests/{name}.out').read_text().splitlines()==want,name
    pos=positions(); identity=list(range(54)); results={}
    for k,states in tr.items():
        s=pos[:];r=[]
        for i,a in enumerate(states):
            if i:s=[move(q,k[(i-1)%len(k)]) for q in s]
            assert [s.index(q) for q in pos]==a,(k,i)
            if i and i%len(k)==0 and a==identity:r.append(i//len(k))
        results[k]=r
    assert results=={'FFRR':[6],'FR':[105],'FRfr':[],'FRrf':[1],'FFR':[]}
    assert digest(sum(tr.values(),[]))==(base/'tests/baseline.sha256').read_text().strip()
    c=cycles(tr['FFRR'][4])
    print('FFRR cycles:',c)
    assert {len(s) for s in c}=={1,2,3}
    print('All checks passed:',results, sum(map(len,tr.values())), 'states, including initial states.')
    (base/'tests/cycles.json').write_text(json.dumps(c))
