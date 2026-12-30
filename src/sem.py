"""What does this button mean? A small ready-made sentence encoder (multilingual-e5-small, MIT licence, used as it is) compares the words on a button with example phrases for each meaning.
It is asked only about buttons whose words the exact rules do not know, and it may only suggest a next step. What was ordered is always read from the basket."""
import os,json,glob,re,hashlib; import numpy as np
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','sem')
class Sem:
    one=None
    def __init__(s,threads=1):
        import onnxruntime as ort; from tokenizers import Tokenizer
        o=ort.SessionOptions(); o.intra_op_num_threads=threads; o.inter_op_num_threads=1; s.n=ort.InferenceSession(f'{D}/e5s_int8.onnx',o,providers=['CPUExecutionProvider']); s.t=Tokenizer.from_file(f'{D}/tokenizer.json').compile(); s.memo={}; s.M=None
    @classmethod
    def get(c):
        if c.one is None: c.one=c(); c.one.bank()
        return c.one
    def emb(s,T):
        N=[t for t in dict.fromkeys(T) if t not in s.memo]
        for t in N:      # one at a time: the 8-bit model gives slightly different numbers in batches
            e=s.t.encode('query: '+t); a=np.array([list(e.ids)[:40]],np.int64); h=s.n.run(None,dict(input_ids=a,attention_mask=np.ones_like(a),token_type_ids=np.zeros_like(a)))[0][0].mean(0); s.memo[t]=h/np.linalg.norm(h)
        return np.stack([s.memo[t] for t in T])
    def bank(s,files=None):
        F=files or sorted(glob.glob(f'{D}/bank_*.json')); P=[]
        for f in F:
            for m,L in json.load(open(f)).items(): P+=[(m,clean(x)) for x in L if clean(x)]
        P=list(dict.fromkeys(P)); k=hashlib.md5(json.dumps(P,ensure_ascii=False).encode()).hexdigest()[:10]; c=f'{D}/bank_{k}.npy'
        s.L=np.array([m for m,_ in P]); s.T=[x for _,x in P]
        if os.path.exists(c): s.M=np.load(c)
        else: s.M=s.emb(s.T); np.save(c,s.M)
        s.names=sorted(set(s.L)); return s
    def score(s,t,k=5):
        """Each meaning gets the mean similarity of its k nearest phrases, compared with the average phrase of the bank."""
        q=s.emb([clean(t)])[0]; v=s.M@q; o={}
        for m in s.names: w=np.sort(v[s.L==m])[::-1]; o[m]=float(.5*w[0]+.5*w[:k].mean())
        return o
    def best(s,t,among=None):
        o=s.score(t); K=sorted(((v,m) for m,v in o.items() if among is None or m in among),reverse=True); return K[0][1],K[0][0]-K[1][0],K
PR=re.compile(r'[+＋]?\s*[₩\\W]?\s*\d{1,3}(,\d{3})+\s*원?|\d+\s*원')
def clean(t): return re.sub(r'\s+',' ',re.sub(r'[^0-9A-Za-z가-힣&+%/·,.?!()\-\s]',' ',PR.sub(' ',t))).strip()
ROLE=dict(here='here',togo='togo',start='start',add='add',cart='cart',pay='pay',next='next',decline='decline',close='decline',accept='accept',keep='keep',browse='back',back='back',home='home',clear='clear',staff='staff',more='more',prev='prev',hot='hot',ice='ice',card='card',easy='easy',cash='cash')
SZ=dict(small='S',medium='M',large='L')
NEG=re.compile('안|않|없|말고|밖|빼고|not|no |without')
def ranked(s,t,mp):
    o={}
    for m,v in s.score(t).items(): r=mp.get(m,'-'+m); o[r]=max(o.get(r,-1),v)
    return sorted(((v,r) for r,v in o.items()),reverse=True)
def sem_role(t,lo=.90,gap=.008):
    """A role for a drawn button whose words no rule knows. Headings, products, tabs and sizes compete as 'not a button', and the best meaning must win by a clear gap."""
    c=clean(t)
    if not 2<=len(re.sub(r'\s','',c))<=20 or not re.search('[가-힣A-Za-z]{2}',c): return None,0.
    K=ranked(Sem.get(),t,ROLE); (v,r),(w,q)=K[0],K[1]
    if r[0]=='-' or v<lo or v-w<gap*(1.5 if NEG.search(c) else 1): return None,0.
    if r in('card','easy','cash') and not re.search('카드|신용|체크|결제|페이|현금|동전|지폐|투입|리더|꽂|바코드|상품권|계산|pay|ic|qr|cash|card',c.lower()): return None,0.      # '일반' (a cup size) lies close to 일반 카드
    return r,float(min(.94,.8+v-w))
def sem_size(t,lo=.88,gap=.004):
    c=clean(t)
    if not 1<=len(re.sub(r'\s','',c))<=12: return None
    K=ranked(Sem.get(),t,SZ); (v,r),(w,q)=K[0],K[1]
    return r if r[0]!='-' and v>=lo and v-w>=gap else None
def contrast(a,b,x,y,gap=.04,lo=.88):
    """Two buttons that answer one question. Returns (meaning of a, meaning of b) if one leans clearly to x and the other to y, and at least one of them has x or y as its best meaning."""
    S=Sem.get(); cut=lambda t:[t]+[q for q in (re.sub(r'\([^)]*\)','',t),' '.join(re.findall(r'\(([^)]*)\)',t))) if len(q.strip())>=2 and '(' in t]
    P=[(S.score(u),S.score(v)) for u,v in zip(cut(a),cut(b))] if len(cut(a))==len(cut(b)) else [(S.score(a),S.score(b))]; A,B=max(P,key=lambda q:abs(q[0][x]-q[0][y]-q[1][x]+q[1][y])); da,db=A[x]-A[y],B[x]-B[y]; top=[max(o,key=o.get) in(x,y) for o in (A,B)]
    if abs(da-db)<gap or not any(top) or max(A[x],A[y])<lo or max(B[x],B[y])<lo: return None
    f=x if da>db else y; g=y if da>db else x; k=(da if f==x else -da,db if g==x else -db)
    return (f,g) if max(k)>.02 and min(k)>-.025 else None
