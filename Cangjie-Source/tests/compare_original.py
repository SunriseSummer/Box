"""Optional: rerun the comparison with the user's original 素材.zip, unchanged."""
import sys,zipfile,subprocess,tempfile,re,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as temp, zipfile.ZipFile(sys.argv[1]) as src:
    output=Path(temp);pkg=output/'cube';pkg.mkdir()
    for f in ['cube','matrix','permutation','rotation']:
        (pkg/f'{f}.cj').write_bytes(src.read(f'Examples/Cube/src/{f}.cj'))
    (pkg/'main.cj').write_bytes((root/'tests/baseline_main.cj').read_bytes())
    subprocess.run(['cjc','-p',str(pkg),'-o',str(output/'reference')],cwd=temp,check=True)
    trace=subprocess.check_output([str(output/'reference')],text=True,cwd=temp)
states=[]
for block in trace.split('>> ')[1:]:
    a=[9*'FRUBLD'.index(f)+int(i)-1 for f,i in re.findall(r'([FRUBLD])([1-9])',block)]
    assert len(a)==54
    # Change the unfolded U / LFR / D / B display to face-major order F R U B L D.
    states.append([a[i] for i in [12,13,14,21,22,23,30,31,32,15,16,17,24,25,26,33,34,35,*range(9),*range(45,54),9,10,11,18,19,20,27,28,29,*range(36,45)]])
assert len(states)==250
h=hashlib.sha256(bytes(sum(states,[]))).hexdigest()
assert h==(root/'tests/baseline.sha256').read_text().strip()
print('Verified the original engine across 250 states:',h)
