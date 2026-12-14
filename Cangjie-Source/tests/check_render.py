"""Check the 3D shots against rigidly attached stickers, then sample the released MP4.
Run from the source directory after build.sh, or pass the path to the released movie.
Uses an instrumented copy of optic.cpp, compiled into a temporary directory.
"""
from pathlib import Path
import ctypes as ct
import sys, subprocess as sp, tempfile, collections
import numpy as np
from scipy.spatial.transform import Rotation
base=Path(__file__).resolve().parents[1]
movie=(Path(sys.argv[1]) if len(sys.argv)>1 else base/'build/Cangjie-1.0.6.mp4').resolve()
sys.path.insert(0,str(base/'film'))
from check import read
# The six printed nets, in the order used by tests/cube.out.
home=[]; normal=[]
for face in 'FRUBLD':
    for row in range(3):
        for col in range(3):
            x,y=col-1,1-row
            home.append(dict(F=(x,y,1),R=(1,y,-x),U=(x,1,-y),
                             B=(x,-y,-1),L=(-1,y,x),D=(x,-1,y))[face])
            normal.append(dict(F=(0,0,1),R=(1,0,0),U=(0,1,0),
                               B=(0,0,-1),L=(-1,0,0),D=(0,-1,0))[face])
home=np.array(home,dtype=float);normal=np.array(normal,dtype=float)

def turn(pos,normals,ch,fraction):
    # Positive axis points out of the chosen face. The observer faces its centre.
    axis=np.array((0,0,1) if ch.upper()=='F' else (1,0,0))
    mask=pos@axis>.5
    rad=(-1 if ch.isupper() else 1)*np.pi/2*fraction
    rot=Rotation.from_rotvec(rad*axis)
    pos[mask]=rot.apply(pos[mask])
    normals[mask]=rot.apply(normals[mask])

def reference():
    all_states={}
    for key,path in read()[1].items():
        pos=home.copy(); norm=normal.copy()
        states=[]
        for i,state in enumerate(path):
            if i:
                turn(pos,norm,key[(i-1)%len(key)],1)
                pos=np.rint(pos);norm=np.rint(norm)
            assert sorted(state)==list(range(54))
            assert np.array_equal(pos[state],home) and np.array_equal(norm[state],normal),(key,i)
            # All stickers of each original corner or edge must share one centre.
            assert len(np.unique(pos,axis=0))==26
            states.append((pos.copy(),norm.copy()))
        all_states[key]=states
    return all_states

def hook(folder):
    # Observe the actual centres and normals sent to the enamel shader.
    code=(base/'film/optic.cpp').read_text()
    line='side(center,m*us[f],m*vs[f],m*axes[f],face?state[index]/9:-1,face?1.f:.63f);'
    assert code.count(line)==1
    code=code.replace(line,'''if(face){
        float *at=reinterpret_cast<float*>(out)+7*state[index];
        V dir=m*axes[f];
        at[0]=center.x;at[1]=center.y;at[2]=center.z;
        at[3]=dir.x;at[4]=dir.y;at[5]=dir.z;at[6]=state[index]/9;
    }''').replace('depth.resize(w*h);','w=h=0;depth.resize(w*h);').replace('for(int j=0;j<hh;j++)','return;for(int j=0;j<hh;j++)')
    p=folder/'probe.cpp';p.write_text(code)
    lib=folder/'probe.so'
    sp.run(['g++','-O3','-ffast-math','-std=c++17','-fPIC','-shared',str(p),'-o',str(lib)],check=True)
    return ct.CDLL(str(lib)).cube

def collect(folder):
    import visual as v
    observe=hook(folder); observe.argtypes=v.engine.cube.argtypes; observe.restype=None
    original=v.cube
    paths=collections.defaultdict(list)
    def record(_out,w,h,ss,pp,ids):
        geom=np.full((54,7),np.nan,dtype=np.float32)
        observe(geom.ctypes.data,w,h,ss,pp,ids)
        p=np.ctypeslib.as_array(ct.cast(pp,ct.POINTER(ct.c_float)),shape=(12,)).astype(float)
        assert np.all(geom[:,6]==np.arange(54)//9)
        paths[idx].append((key,step,p,geom[:,:6]))
    def capture(x,y,size,t,k='FFRR',s=0,*args,**kw):
        nonlocal key,step
        key=k;step=s
        original(x,y,size,t,k,s,*args,**kw)
    key=step=None
    v.cube=capture; v.engine.cube=record
    # Skip page decoration only. Run all shot controllers at the actual frame times.
    for name in ('background brand over ribbon orbit glow disc dot line arrow mid txt rise box arc oval '
                 'heading strip chapter codeblock grid literal result tree ring brandmark').split():
        setattr(v,name,lambda *args,**kw:None)
    for idx in range(32*360):
        v.frame(idx//360,(idx%360)/24)
    return paths

def audit(paths,states):
    # Each point carries its original immutable sticker id. Physical motion is
    # independent of the renderer switching its index buffer at quarter turns.
    max_error=0.;calls=0;count=collections.Counter();active=0
    groups=collections.defaultdict(list)
    for idx,records in paths.items():
        for instance,(key,step,p,geom) in enumerate(records):
            x,y,scale,yaw,pitch,roll,gap,axis,theta,shine,dist,scatter=p
            n=int(step);u=step-n;calls+=1
            groups[idx//360,instance,key].append(step)
            count[idx//360]+=1
            xyz,norms=[a.copy() for a in states[key][n]]
            if scatter: # decorative exploded view, in the current slot coordinates
                a=Rotation.from_euler('yz',np.stack((xyz[:,2],xyz[:,0]-xyz[:,1]),axis=-1)*scatter)
                norms=a.apply(norms)
            if u:
                turn(xyz,norms,key[n%len(key)],u)
                active+=1
            ref=Rotation.from_euler('yxz',[yaw,pitch,roll]).apply(np.concatenate((xyz*(1+gap),norms)))
            err=np.max(abs(ref-np.concatenate((geom[:,:3],geom[:,3:]))))
            assert err<2e-6,(idx,key,step,err)
            max_error=max(max_error,err)
    turns=sum(round(max(s)-min(s)) for s in groups.values())
    print('3D scene indices / cube instances per frame summed:',dict(count))
    print(f'{len(count)} shots, {len(paths)} frames, {calls} cube poses, {active} mid-turn poses, {turns} quarter turns.')
    print(f'{calls*54} sticker poses checked. Max coordinate / normal error {max_error:.3g}.',flush=True)


def visible(p,geom):
    x,y,scale,yaw,pitch,roll,gap,axis,theta,shine,dist,scatter=p
    # The centre of the face enamel is .519 cubie units from the centre.
    ctr=geom[:,:3].astype(float);norm=geom[:,3:].astype(float)
    surf=ctr+.519*norm
    eye=np.array([0,0,dist]);ray=eye-surf
    front=(norm*ray).sum(axis=1)>.26*np.linalg.norm(ray,axis=1)
    xy=np.array([x,y])+surf[:,:2]*np.array([1,-1])*scale*dist/ray[:,2:]
    test=np.flatnonzero(front & (xy[:,0]>=6) & (xy[:,0]<1914) & (xy[:,1]>=6) & (xy[:,1]<930))
    if not test.size:return [],[],[]
    if theta or gap or scatter:
        # Conservative occlusion: each cubie, including enamel, is inside an
        # oriented box of half-width .52. Skip hidden and near-tangent samples.
        cam=Rotation.from_euler('yxz',[yaw,pitch,roll])
        slots=np.unique(home,axis=0)
        angles=np.zeros((len(slots),3))
        if scatter:
            angles[:,0]=scatter*slots[:,2]
            angles[:,1]=scatter*(slots[:,0]-slots[:,1])
        angles[:,2]=theta*(slots[:,2 if not axis else 0]>.5)
        rot=cam*Rotation.from_euler('yzx',angles) if axis else cam*Rotation.from_euler('yz',np.stack((angles[:,0],angles[:,1]+angles[:,2]),axis=-1))
        centres=cam.apply(Rotation.from_euler('x' if axis else 'z',angles[:,2:3]).apply(slots*(1+gap)))
        r=rot.as_matrix()
        o=np.einsum('ni,nij->nj',eye-centres,r)
        d=np.einsum('ki,nij->knj',-ray[test],r)
        d[abs(d)<1e-10]=1e-10
        lo=(-.52-o)/d;hi=(.52-o)/d
        entry=np.minimum(lo,hi).max(axis=2); leave=np.maximum(lo,hi).min(axis=2)
        blocked=(entry<leave)&(entry<.998)&(leave>0)&(np.linalg.norm(ctr[test,None,:]-centres,axis=2)>.1)
        test=test[~blocked.any(axis=1)]
    xx,yy=xy[test].astype(int).T
    return test,xx,yy

def sample_frame(paths,i,im):
    data=[]
    for instance,(key,step,p,geom) in enumerate(paths[i]):
        if p[2]<28:continue
        ids,x,y=visible(p,geom)
        if not len(ids):continue
        # 3x3 median at the measured sticker centres.
        samples=im[y[:,None]+np.repeat([-1,0,1],3),x[:,None]+np.tile([-1,0,1],3)]
        pix=np.median(samples,axis=1)
        data.append(np.column_stack((np.full(len(ids),i),np.full(len(ids),instance),ids,x,y,pix)))
    return data

def sample_scene(sc):
    first=sc*360
    args=['ffmpeg','-v','error','-threads','2','-ss',str(sc*15),'-i',str(movie),'-map','0:v:0','-an','-frames:v','360','-filter_threads','1','-pix_fmt','rgb24','-f','rawvideo','-']
    rows=[]
    with sp.Popen(args,stdout=sp.PIPE) as proc:
        for j in range(360):
            f=proc.stdout.read(1920*1080*3)
            if first+j in paths:
                img=np.frombuffer(f,np.uint8).reshape(1080,1920,3)
                rows.extend(sample_frame(paths,first+j,img))
        assert proc.wait()==0
    return np.concatenate(rows).astype(int)

def verify_samples(a):
    # Skip title wipes and full-screen fades. Remaining samples are clear
    # sticker centres seen head-on or at moderate incidence, not just landings.
    sc=a[:,0]//360;j=a[:,0]%360
    trans=[1,5,10,11,15,17,20,21,22,25,26,28,31]
    mask=~((np.isin(sc,trans)&(j<=11))|(np.isin(sc+1,trans)&(j>=349))|
           ((sc==0)&(j<17))|((sc==31)&(j>=336)))
    a=a[mask];sc=sc[mask]
    labels=a[:,2]//9
    rgb=a[:,5:]
    r,g,b=rgb.T
    hue=np.rad2deg(np.arctan2((g-b)*np.sqrt(3),2*r-b-g))%360
    # Coarse colour families, independent of the renderer's lighting equations.
    pred=np.select([
      (g-r>65)&(hue>=175)&(hue<220),
      (r-g>30)&(r-b>45)&(g-b<48),
      (g-b>50)&(r-b>75),
      (b-g>35)&(r>g)&(b>=r),
      (g-r>65)&(hue>=135)&(hue<175),
      (np.ptp(rgb,axis=1)<70)&(b>=r-15)&(r<=g+4)
    ],[0,1,3,4,5,2],default=-1)
    bad=(pred!=labels)|(rgb.max(axis=1)<125)
    print('Clear centre samples:',len(a),'in',len(set(a[:,0])),'frames.')
    for i in sorted(set(sc)):
        m=sc==i
        print(f'  scene {i:02d}: {m.sum():5d} samples, {(bad&m).sum():3d} colour mismatches')
    for key,k in [('cyan',0),('green',5),('violet',4)]:
        m=labels==k
        print(f'{key}: hue {hue[m].min():.1f}..{hue[m].max():.1f} deg, min channel separation {np.ptp(rgb[m],axis=1).min()}')
    print('Total colour mismatches:',int(bad.sum()),flush=True)
    assert not bad.any(),a[bad][:6]

if __name__=='__main__':
    from multiprocessing import get_context
    states=reference()
    print('Reference trace:',sum(len(p) for p in states.values()),'states.')
    with tempfile.TemporaryDirectory() as tmp:
        paths=collect(Path(tmp))
    audit(paths,states)
    with get_context('fork').Pool(4) as pool:
        samples=pool.map(sample_scene,sorted({i//360 for i in paths}))
    verify_samples(np.concatenate(samples))
