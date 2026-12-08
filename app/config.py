import os
from functools import lru_cache
from dotenv import load_dotenv
load_dotenv()

@lru_cache(maxsize=1)
def db():
    from pymongo import MongoClient
    uri = os.getenv('MONGODB_URI')
    if not uri:
        raise RuntimeError('Defina MONGODB_URI en un archivo .env local (NO subirlo a Git).')
    return MongoClient(uri, serverSelectionTimeoutMS=15000)['UniversidadNovaRAG']

@lru_cache(maxsize=1)
def text_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')

@lru_cache(maxsize=1)
def clip_model():
    from transformers import CLIPModel, CLIPProcessor
    name='openai/clip-vit-base-patch32'
    return CLIPModel.from_pretrained(name), CLIPProcessor.from_pretrained(name)

def encode_text(texts):
    model=text_model()
    return model.encode(texts, normalize_embeddings=True, show_progress_bar=False).tolist()

def encode_clip_text(text):
    import torch
    model, processor = clip_model()
    model.eval()
    inputs=processor(text=[text], return_tensors='pt', padding=True, truncation=True)
    with torch.no_grad():
        v=model.get_text_features(**inputs)
    # Transformers >= 4 y < 5 devuelve tensor en la version fijada.
    if hasattr(v,'pooler_output'): v=v.pooler_output
    v=v / v.norm(dim=-1,keepdim=True)
    return v[0].tolist()

def encode_clip_image(image):
    import torch
    model, processor=clip_model()
    model.eval()
    inputs=processor(images=image.convert('RGB'),return_tensors='pt')
    with torch.no_grad():
        v=model.get_image_features(**inputs)
    if hasattr(v,'pooler_output'): v=v.pooler_output
    v=v / v.norm(dim=-1,keepdim=True)
    return v[0].tolist()
