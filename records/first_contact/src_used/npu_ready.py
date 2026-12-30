"""Prepares the Korean reader for the DX-M1's published limits, without any retraining and without touching the original file.
1. keeps under 4,080 output characters (KS X 1001 common syllables first, then other common ones, digits, letters, signs); 2. fixes every size (batch 1, height 48, width 160/320/640);
3. lists every remaining operator so it can be compared with DEEPX's operator page. It does NOT compile for the chip: that needs the DEEPX compiler and is a week-1 test."""
import onnx,numpy as np,yaml,os,sys,collections; from onnx import numpy_helper as nh
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','models'); N='korean_PP-OCRv5_mobile_rec_onnx_inference'; CAP=4000
def ksx():
    o=[]
    for a in range(0xB0,0xC9):
        for b in range(0xA1,0xFF): o.append(bytes([a,b]).decode('euc-kr'))
    return o
def keep_ids(chars):
    """Order: blank, space, ASCII and price signs, 2,350 KS X 1001 syllables, then syllables that differ from those only by a simple final consonant, until CAP."""
    ix={c:i for i,c in enumerate(chars)}; k=[0,len(chars)-1]; add=lambda c: c in ix and ix[c] not in ks and (k.append(ix[c]),ks.add(ix[c])); ks=set(k)
    for c in [chr(i) for i in range(33,127)]+list('₩￦×·…、。“”‘’–—→←▶◀▲▼△▽○●◎★☆■□◆◇℃％＋－（）［］／：～½¼㎖ℓ㏄①②③④⑤'): add(c)
    for c in ksx(): add(c)
    S=set(ksx())
    for f in (0,4,8,16,17,21,1,19,20,27,7,22,26,25,24,23,18,10,2):     # finals by how often menus use them
        for i in range(0xAC00,0xD7A4):
            if len(k)>=CAP: break
            if (i-0xAC00)%28==f: add(chr(i))
    return np.array(sorted(k))
def build(widths=(160,320,640)):
    y=yaml.safe_load(open(f'{R}/{N}.yml',encoding='utf-8')); chars=['']+[str(c) for c in y['PostProcess']['character_dict']]+[' ']; K=keep_ids(chars); print('characters',len(chars),'->',len(K)); out=[]
    from onnxsim import simplify
    for w in widths:
        m=onnx.load(f'{R}/{N}.onnx')
        for t in m.graph.initializer:
            a=nh.to_array(t)
            if a.ndim>=1 and a.shape[-1]==len(chars): t.CopyFrom(nh.from_array(a[...,K].copy(),t.name))
        for n in m.graph.node:
            if n.op_type=='Constant':
                for q in n.attribute:
                    if q.name=='value':
                        a=nh.to_array(q.t)
                        if a.ndim>=1 and a.shape[-1]==len(chars): q.t.CopyFrom(nh.from_array(a[...,K].copy(),q.t.name))
        m.ir_version=8
        m,ok=simplify(m,overwrite_input_shapes={'x':[1,3,48,w]}); p=f'{R}/korean_rec_dx_{w}.onnx'; assert ok; onnx.save(m,p); out.append(p); print(w,round(os.path.getsize(p)/1e6,1),'MB',dict(collections.Counter(n.op_type for n in m.graph.node)))
    open(f'{R}/korean_rec_dx_chars.txt','w',encoding='utf-8').write('\n'.join(chars[i] for i in K)); return out,K,chars
if __name__=='__main__': build()
