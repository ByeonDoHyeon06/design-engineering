"""Optional local encoders and a content-addressed cache for document vectors only."""
from functools import lru_cache
import hashlib
from pathlib import Path
import re
import sqlite3


def passages(title, hints, body):
    """Keep example questions independent of long English explanations."""
    yield title
    for hint in hints.splitlines():
        if len(hint.split()) >= 3:
            yield hint
    for section in re.split(r"(?m)^## ", body):
        section = section.strip()
        if not section or section.startswith(("# ", "검색어\n", "Queries\n")):
            continue
        for offset in range(0, len(section), 240):
            yield section[offset:offset + 300]


def _identity(folder):
    digest = hashlib.sha256(str(folder).encode())
    for path in sorted(folder.rglob("*")):
        if path.is_file() and path.suffix not in {".sqlite", ".pyc"}:
            st = path.stat()
            digest.update(f"{path.relative_to(folder)}:{st.st_size}:{st.st_mtime_ns}\n".encode())
    return digest.hexdigest()


@lru_cache(maxsize=1)
def _encoder(folder, identity):
    # Keep one instance for repeat queries in a long-lived process.
    if not (folder / "model.onnx").is_file():
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise ValueError("Install sentence-transformers to use this local model.") from exc
        model = SentenceTransformer(str(folder), local_files_only=True, trust_remote_code=False)
        return lambda texts: model.encode(texts, show_progress_bar=False)

    # A compact alternative for mean-pooled multilingual E5 exports.
    try:
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
    except ImportError as exc:
        raise ValueError("Install onnxruntime, numpy and tokenizers for local E5.") from exc
    ort.disable_telemetry_events()
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    session = ort.InferenceSession(str(folder / "model.onnx"), opts, providers=["CPUExecutionProvider"])
    tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=128)
    tokenizer.enable_padding(pad_id=tokenizer.token_to_id("<pad>") or 0)
    names = {i.name for i in session.get_inputs()}

    def encode(texts):
        tokens = tokenizer.encode_batch(texts)
        inputs = {name: np.asarray([getattr(t, field) for t in tokens], dtype=np.int64)
                  for name, field in (("input_ids", "ids"), ("attention_mask", "attention_mask"),
                                      ("token_type_ids", "type_ids")) if name in names}
        hidden = session.run(None, inputs)[0]
        mask = inputs["attention_mask"][:, :, None]
        if hidden.ndim != 3:
            raise ValueError("Expected a token-level E5 ONNX export.")
        return (hidden * mask).sum(axis=1) / mask.sum(axis=1).clip(min=1)
    return encode


def similarities(query, entries, model_path, db_path):
    folder = Path(model_path).expanduser().resolve()
    if not folder.is_dir():
        raise ValueError("Embedding model must be an existing LOCAL directory.")
    try:
        import numpy as np
    except ImportError as exc:
        raise ValueError("Local embeddings require numpy.") from exc
    identity = _identity(folder)
    try:
        encode = _encoder(folder, identity)
    except Exception as exc:
        raise ValueError(f"Cannot load local embedding model at {folder}. Check the model files and dependencies.") from exc

    def normalized(texts):
        vectors = np.asarray(encode(texts), dtype=np.float32)
        if vectors.ndim != 2 or len(vectors) != len(texts) or not np.isfinite(vectors).all():
            raise ValueError("Invalid local embedding output.")
        return vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-12)

    e5 = (folder / "model.onnx").is_file()
    q = normalized(["query: " + query if e5 else query])[0]
    groups = [["passage: " + text if e5 else text for text in passages(row[1], row[7], row[6])]
              for row in entries]
    keys = {text: hashlib.sha256(text.encode()).digest() for group in groups for text in group}
    db = sqlite3.connect(Path(db_path).with_suffix(".vectors.sqlite"))
    try:
        db.execute("CREATE TABLE IF NOT EXISTS vectors (model TEXT, digest BLOB, value BLOB, PRIMARY KEY(model,digest))")
        cache = {key: np.frombuffer(value, dtype=np.float32) for key, value in
                 db.execute("SELECT digest,value FROM vectors WHERE model=?", (identity,))
                 if len(value) == q.nbytes}
        missing = [text for text, key in keys.items() if key not in cache]
        missing.sort(key=len)
        for start in range(0, len(missing), 16):
            batch = missing[start:start + 16]
            for text, vector in zip(batch, normalized(batch)):
                cache[keys[text]] = vector
        stale = cache.keys() - set(keys.values())
        if stale:
            db.executemany("DELETE FROM vectors WHERE model=? AND digest=?", ((identity, k) for k in stale))
        if missing:
            db.executemany("INSERT OR REPLACE INTO vectors VALUES (?,?,?)",
                           ((identity, keys[t], cache[keys[t]].tobytes()) for t in missing))
        db.commit()
        return [max(float(q @ cache[keys[t]]) for t in group) for group in groups]
    finally:
        db.close()
