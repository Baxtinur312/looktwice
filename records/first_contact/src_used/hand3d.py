"""Rigged hand (MIT, WebXR generic-hand) posed as a pointing hand. World: mm, x right, y down, z into the screen."""
import json,struct,os,numpy as np
A=os.path.join(os.path.dirname(__file__),'..','assets')
def _load(p):
    d=open(p,'rb').read(); n=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+n]); B=d[20+n+8:]
    ty={5126:np.float32,5121:np.uint8,5123:np.uint16}; nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
    def acc(i):
        a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); c=nc[a['type']]
        return np.frombuffer(B,ty[a['componentType']],a['count']*c,o).reshape(a['count'],c)
    return j,acc
def _q(q):
    x,y,z,w=q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def rot(ax,a):
    ax=np.asarray(ax,float); ax=ax/np.linalg.norm(ax); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
class Hand:
    def __init__(s,side='right'):
        j,acc=_load(f'{A}/hand_{side}.glb'); pr=j['meshes'][0]['primitives'][0]; at=pr['attributes']
        s.V=acc(at['POSITION']).astype(float); s.F=acc(pr['indices']).reshape(-1,3).astype(int)
        s.J=acc(at['JOINTS_0']).astype(int); s.W=acc(at['WEIGHTS_0']).astype(float); s.W/=s.W.sum(1,keepdims=True)
        sk=j['skins'][0]; s.names=[j['nodes'][i]['name'] for i in sk['joints']]; ib=acc(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).astype(float)
        s.B=np.linalg.inv(ib); s.ib=ib; s.side=side
        s.ix={n:i for i,n in enumerate(s.names)}
        _,iv=np.unique(np.round(s.V,5),axis=0,return_inverse=True); s.weld=iv.ravel()
        wp=s.B[s.ix['wrist']][:3,3]; mp=s.B[s.ix['middle-finger-phalanx-proximal']][:3,3]; d=(wp-mp)/np.linalg.norm(wp-mp); t=(s.V-mp)@d; s.wrist_ring=np.where(t>t.max()-.012)[0]; s.palm_ring=np.where((t>t.max()*.35)&(t<t.max()*.5))[0]
    def pose(s,curl=1.0,thumb=.5,spread=0.,index_bend=.1):
        """Forward kinematics on the bind pose. Joint -Z points to the tip, X is the flexion axis."""
        P={n:s.B[i].copy() for n,i in s.ix.items()}
        def bend(chain,ang):
            # rotate each joint and everything after it about its own local X axis
            for k,a in enumerate(ang):
                n=chain[k]; M=P[n]; o=M[:3,3].copy(); R=rot(M[:3,0],a)
                for m in chain[k:]:
                    P[m][:3,3]=R@(P[m][:3,3]-o)+o; P[m][:3,:3]=R@P[m][:3,:3]
        for f in ['middle','ring','pinky']:
            bend([f'{f}-finger-phalanx-proximal',f'{f}-finger-phalanx-intermediate',f'{f}-finger-phalanx-distal',f'{f}-finger-tip'],[-1.25*curl,-1.6*curl,-.9*curl])
        bend(['index-finger-phalanx-proximal','index-finger-phalanx-intermediate','index-finger-phalanx-distal','index-finger-tip'],[-index_bend,-index_bend,-index_bend*.6])
        bend(['thumb-phalanx-proximal','thumb-phalanx-distal','thumb-tip'],[-.6*thumb,-.7*thumb])
        M=np.stack([P[n] for n in s.names])@s.ib
        Vh=np.c_[s.V,np.ones(len(s.V))]; v=np.einsum('vk,vkij,vj->vi',s.W,M[s.J],Vh)[:,:3]
        return v,P
    def place(s,tip,pitch=50,yaw=0,roll=0,scale=1.,**kw):
        """Index fingertip at `tip` (mm). pitch: angle between finger and the screen plane (deg)."""
        key=tuple(sorted(kw.items())); s.pc=getattr(s,'pc',{}); s.pc[key]=s.pc.get(key) or s.pose(**kw); v,P=s.pc[key]; a=P['index-finger-phalanx-proximal'][:3,3]; b=P['index-finger-tip'][:3,3]
        f=(b-a)/np.linalg.norm(b-a); up=P['index-finger-metacarpal'][:3,1]; up=up-f*(up@f); up/=np.linalg.norm(up); r=np.cross(f,up)
        p,y=np.radians(pitch),np.radians(yaw)
        F=np.array([np.sin(y)*np.cos(p),-np.cos(y)*np.cos(p),np.sin(p)])          # finger direction: up the screen and into it
        U=np.array([0,-np.sin(p),-np.cos(p)]); U=U-F*(U@F); U/=np.linalg.norm(U); U=rot(F,np.radians(roll))@U; R=np.cross(F,U)
        Rm=np.stack([R,U,F],1)@np.stack([r,up,f],1).T
        # true finger pad extreme: farthest vertex along finger direction among tip-weighted vertices
        w=(v-b)@Rm.T*1000*scale; ti=s.ix['index-finger-tip']; d=s.ix['index-finger-phalanx-distal']
        m=(s.W*((s.J==ti)|(s.J==d))).sum(1)>.6; k=np.argmax(w[m]@np.array([0,-.25,1.])); off=w[m][k]
        return w-off+np.asarray(tip,float)
if __name__=='__main__':
    h=Hand(); print(h.names); v,P=h.pose(0,0); print({n:np.round(P[n][:3,3]*1000).tolist() for n in ['wrist','index-finger-tip','thumb-tip','pinky-finger-tip']}); print(np.round(P['index-finger-phalanx-proximal'],2)); print(h.V.min(0),h.V.max(0))
