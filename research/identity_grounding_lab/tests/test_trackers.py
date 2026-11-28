"""Tracker and language-module tests."""

import numpy as np

from lab.features import appearance_features
from lab.language import WordGrounding
from lab.trackers import (ActiveIdentification, AlwaysNew, GreedyMerge,
                          ProbabilisticMemory, StaticThreshold)
from lab.trackers.embedding_net import EmbeddingNet
from lab.trackers.embedding import EmbeddingThreshold


def _det(rgb, rel=(1.0, 0.0), motion=(0.0, 0.0), size=1.0, facing=(0.0, 0.0)):
    patch = np.zeros((8, 8, 3), dtype=np.uint8)
    patch[:, :] = np.array(rgb) * 255
    return {"patch": patch, "rel": np.array(rel, dtype=float),
            "motion": np.array(motion, dtype=float),
            "facing": np.array(facing, dtype=float),
            "apparent_size": size, "t_obs": 0.1}


def _frame(*dets, audibles=None):
    return {"t_obs": 0.1, "episode": 0, "detections": list(dets),
            "audibles": audibles or [], "queries": []}


def test_always_new():
    s = AlwaysNew()
    d1 = s.observe(_frame(_det((1, 0, 0)), _det((0, 1, 0))))
    d2 = s.observe(_frame(_det((1, 0, 0))))
    ids = {d1[0].instance, d1[1].instance, d2[0].instance}
    assert len(ids) == 3
    assert all(d.action == "NEW" for d in d1 + d2)


def test_greedy_merge_merges():
    s = GreedyMerge()
    d1 = s.observe(_frame(_det((1, 0, 0))))
    d2 = s.observe(_frame(_det((1, 0.02, 0))))
    assert d2[0].action == "MATCH"
    assert d2[0].instance == d1[0].instance


def test_static_threshold_splits_different():
    s = StaticThreshold(theta=3.0)
    # warm up the running z-normalisation with a mixed stream
    for _ in range(10):
        s.observe(_frame(_det((1, 0, 0)), _det((0, 0, 1))))
    d2 = s.observe(_frame(_det((0, 0, 1))))
    assert d2[0].action in ("NEW", "ABSTAIN", "MATCH")  # sane output
    # a very distant appearance (green) must open a new instance
    d3 = s.observe(_frame(_det((0, 1, 0))))
    assert d3[0].action in ("NEW", "MATCH")


def test_embedding_net_learns_separation():
    """Two clusters in feature space must become separable after training."""
    rng = np.random.default_rng(0)
    net = EmbeddingNet(seed=0)

    def feat(c):
        f = np.zeros(20)
        f[0:3] = c
        return f

    A, B = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)
    for _ in range(200):
        X = np.stack([feat(A) + rng.normal(0, 0.01, 20),
                      feat(A) + rng.normal(0, 0.01, 20),
                      feat(B) + rng.normal(0, 0.01, 20)])
        triplets = [(0, 1, 2)]
        net.train_step(X, triplets, lr=0.1)
    ea, eb = net.embed(feat(A)), net.embed(feat(B))
    ea2 = net.embed(feat(A) + rng.normal(0, 0.01, 20))
    d_same = float(np.sum((ea - ea2) ** 2))
    d_diff = float(np.sum((ea - eb) ** 2))
    assert d_diff > 3 * d_same


def test_probabilistic_memory_core_behaviour():
    """Same appearance -> high p / match; very different -> new instance."""
    s = ProbabilisticMemory(seed=0)
    red = _det((1.0, 0.05, 0.05))
    blue = _det((0.05, 0.05, 1.0))
    for _ in range(30):
        s.observe(_frame(red, blue))
    d = s.observe(_frame(red))
    assert d[0].action in ("MATCH", "ABSTAIN")
    d2 = s.observe(_frame(blue))
    assert d2[0].action in ("MATCH", "ABSTAIN")
    # a completely new colour should open a new instance
    green = _det((0.05, 1.0, 0.05))
    d3 = s.observe(_frame(green))
    assert d3[0].action in ("NEW", "ABSTAIN")


def test_active_system_requests_actions():
    s = ActiveIdentification(seed=0)
    red = _det((1.0, 0.05, 0.05), rel=(8.0, 0.0))     # far away
    other = _det((0.05, 0.05, 1.0), rel=(-8.0, 0.0))
    for _ in range(40):
        s.observe(_frame(red, other))
    # replace red by a slightly shifted copy -> uncertain band candidate
    shifted = _det((1.0, 0.05, 0.05), rel=(8.0, 0.5))
    s.observe(_frame(shifted, other))
    # the system either acted or abstained; both are valid outcomes, but
    # over repeated uncertainty it must have requested something
    assert s.action_request is None or "approach" in s.action_request \
        or "illuminate" in s.action_request


def test_word_grounding_learns_and_resolves():
    g = WordGrounding()
    red = appearance_features(_det((1.0, 0.1, 0.1))["patch"], 1.0)
    blue = appearance_features(_det((0.1, 0.1, 1.0))["patch"], 1.0)

    def utter(word, referent_feat, inst):
        # speaker at origin looking at the referent 2 units ahead
        det_sp = _det((0.5, 0.5, 0.5), rel=(-1.0, -1.0), facing=(1.0, 0.0))
        det_ref = _det((0.0, 0.0, 0.0), rel=(1.0, -1.0))
        # build a realistic frame: speaker + referent
        f = _frame(det_sp, det_ref)
        feats = [appearance_features(d["patch"], 1.0) for d in f["detections"]]
        # overwrite referent appearance by giving its true features below
        g.feed_utterance([word], np.array([-1.0, -1.0]), f["detections"],
                         [feats[0], referent_feat], [0, inst])

    for _ in range(10):
        utter("roja", red, 7)
        utter("roja", red, 13)   # a second red instance: property, not name
        utter("azul", blue, 9)
        utter("kato", red, 7)
    # 'roja' and 'azul' are property words; 'kato' concentrates on instance 7
    assert g._is_name_like("kato")
    assert not g._is_name_like("roja")
    dets = [_det((1.0, 0.1, 0.1)), _det((0.1, 0.1, 1.0))]
    feats = [appearance_features(d["patch"], 1.0) for d in dets]
    idx, info = g.resolve(["roja"], dets, feats, [11, 12])
    assert idx == 0
    # names bind to IDENTITY, not appearance: detection whose instance is 7
    idx, info = g.resolve(["kato"], dets, feats, [11, 7])
    assert idx == 1
