"""Compare word search with search by meaning on 500 reports that the final search check does not use.

Building the vectors takes about 25 minutes on an 8 GB Mac and downloads a 64 MB public model. Run it with:
uv run --with fastembed python scripts/search_methods.py
"""
import json

import numpy as np

from approach_review import audit, evidence

VECTORS = audit.ROOT / "data" / "prepared" / "report_vectors.npz"
MODEL = "BAAI/bge-small-en-v1.5"


def main():
    from fastembed import TextEmbedding
    model, r = TextEmbedding(MODEL), evidence.reports()
    if not VECTORS.exists():
        parts = [(i, t[s:s + 1500]) for i, t in enumerate(r.narrative.str.lower())
                 for s in range(0, max(len(t) - 200, 1), 1300)]
        order = sorted(range(len(parts)), key=lambda k: len(parts[k][1]))  # similar lengths run faster together
        v = np.empty((len(parts), 384), "float32")
        for k, x in zip(order, model.embed([parts[j][1] for j in order], batch_size=16)):
            v[k] = x
        np.savez(VECTORS, v=v, owner=[i for i, _ in parts])
    saved = np.load(VECTORS)
    v, owner = saved["v"], saved["owner"]
    kept = set(np.random.default_rng(0).choice(len(r), 500, replace=False).tolist())
    picks = [i for i in np.random.default_rng(1).permutation(len(r)) if i not in kept][:500]
    questions = [r.synopsis.iloc[i][:300] for i in picks]
    near = np.array(list(model.query_embed([q.lower() for q in questions]))) @ v.T
    meaning = np.full((len(picks), len(r)), -1.0)
    for c, i in enumerate(owner):
        meaning[:, i] = np.maximum(meaning[:, i], near[:, c])
    words, weights = evidence.index(True)
    split = words.build_analyzer()
    word = np.stack([np.asarray(weights[:, [words.vocabulary_[t] for t in set(split(q)) if t in words.vocabulary_]].sum(1)).ravel()
                     for q in questions])
    place = lambda a: (-a).argsort(1).argsort(1)
    out = {"questions": len(picks), "model": MODEL}
    for name, a in (("words", word), ("meaning", meaning), ("both", 1 / (20 + place(word)) + 1 / (20 + place(meaning)))):
        k = np.array([(a[j] > a[j, i]).sum() + 1 for j, i in enumerate(picks)])
        out[name] = {"first": float((k == 1).mean()), "in_first_5": float((k <= 5).mean())}
    (audit.ROOT / "reports" / "gate3_search.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
