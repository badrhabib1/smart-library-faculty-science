"""Download the multilingual embedding model once (about 470 MB):  python download_model.py

Run this before a demo so the first search does not have to wait for the download.
"""
from config import Config
from library.services.embeddings import Embedder

print(f"Downloading / loading: {Config.EMBEDDING_MODEL}")
emb = Embedder("sentence-transformers", Config.EMBEDDING_MODEL)
if emb.load_blocking():
    sample = emb.encode(["operating systems", "أنظمة التشغيل"])
    print(f"OK. Vector size: {sample.shape[1]}. Cosine(EN, AR): {float(sample[0] @ sample[1]):.2f}")
else:
    print("FAILED:", emb.error)
    print("Check your internet connection and that 'sentence-transformers' is installed.")
