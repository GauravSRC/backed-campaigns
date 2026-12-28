"""Optional offline embeddings of sanitized archived titles, never target input."""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np

from .archive import Post, digest
from .hydration import Halt

ENCODER = {
    "model": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    "revision": "e8f8c211226b894fcb81acc59f3b34ba3efd5f42",
    "license": "Apache-2.0", "dimensions": 384,
}


def encode_titles(posts: list[Post], cache: Path, deadline: float | None) -> dict:
    import torch
    from sentence_transformers import SentenceTransformer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = None
    vectors = {}
    for start in range(0, len(posts), 512):
        if deadline is not None and time.monotonic() >= deadline:
            raise Halt("Text embedding time budget reached. Resume with private vectors.")
        batch = posts[start:start + 512]
        titles = [p.title for p in batch]
        path = cache / (digest(ENCODER["revision"] + repr(titles) + device) + ".npy")
        if path.exists():
            embeddings = np.load(path, allow_pickle=False)
        else:
            if model is None:
                model = SentenceTransformer(ENCODER["model"], revision=ENCODER["revision"],
                                            device=device, trust_remote_code=False,
                                            model_kwargs={"use_safetensors": True})
                model.eval()
            with torch.inference_mode(), torch.autocast(device_type=device, enabled=device == "cuda"):
                embeddings = model.encode(titles, batch_size=64, show_progress_bar=False,
                                          normalize_embeddings=True).astype(np.float32)
            tmp = path.with_suffix(".tmp.npy")
            np.save(tmp, embeddings, allow_pickle=False)
            tmp.replace(path)
        if embeddings.shape != (len(batch), 384) or not np.isfinite(embeddings).all():
            raise ValueError("Invalid embedding checkpoint")
        vectors.update((p.video, v) for p, v in zip(batch, embeddings))
    return vectors
