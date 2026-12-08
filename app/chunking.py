"""Tres divisores reproducibles, usando las unidades del tokenizador del modelo."""
import re
import numpy as np
from .config import text_model, encode_text

def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+',text.strip()) if s.strip()]

def fixed_size(text, chunk_size=256, overlap=32):
    if not 0<=overlap<chunk_size: raise ValueError('overlap incorrecto')
    tok=text_model().tokenizer
    ids=tok.encode(text,add_special_tokens=False)
    step=chunk_size-overlap
    chunks=[]
    for start in range(0,len(ids),step):
        segment=ids[start:start+chunk_size]
        if segment:
            chunks.append(tok.decode(segment,skip_special_tokens=True).strip())
        if start+chunk_size>=len(ids): break
    return [x for x in chunks if x]

def sentence_aware(text, max_sentences=5, overlap=1):
    s=sentences(text)
    if not s: return []
    if not 0<=overlap<max_sentences: raise ValueError('overlap incorrecto')
    step=max_sentences-overlap
    out=[]
    for i in range(0,len(s),step):
        c=' '.join(s[i:i+max_sentences]);out.append(c)
        if i+max_sentences>=len(s):break
    return out

def semantic(text, threshold=0.80, max_sentences=5):
    s=sentences(text)
    if not s:return []
    vectors=np.asarray(encode_text(s),dtype=float)
    out=[]; current=[s[0]]
    for i in range(1,len(s)):
        similarity=float(np.dot(vectors[i-1],vectors[i]))
        if similarity<threshold or len(current)>=max_sentences:
            out.append(' '.join(current));current=[]
        current.append(s[i])
    if current:out.append(' '.join(current))
    return out

def split_all(text):
    return {'fixed-size':fixed_size(text),'sentence-aware':sentence_aware(text),'semantic':semantic(text)}
