"""Tiny additive contrastive embedding network (method B in the brief).

Final metric: d²(x, y) = ||z_x − z_y||² + ||M(z_x) − M(z_y)||², where z is
the 20-d z-normalised appearance feature and M a 20 -> 24 (ReLU) -> 12 MLP.

Design rationale (measured during development):
  * a plain 20->24->12 normalised metric collapses or under-separates on a
    minority of seeds (all embeddings near-identical -> recall 1, precision
    0), because nothing anchors the metric to the input geometry;
  * the ADDITIVE form anchors it: if M collapses to a constant the metric
    degenerates gracefully to the raw z-space metric (B3), which is already
    strong; the learned component can only add separation where the raw
    space fails;
  * training is triplet hinge (margin 1.0) plus a negative-repulsion term
    (margin 1.6) that keeps gradients alive near the collapsed fixed point.

Parameters: 20*24+24 + 24*12+12 = 504 + 300 = 804 (~3.2 KB fp32) — an order
of magnitude below the project's 2,768-parameter encoder budget.
"""

from __future__ import annotations

import numpy as np

DIM_IN, DIM_H, DIM_M, DIM_OUT = 20, 24, 12, 32
MARGIN = 1.0
MARGIN_REPEL = 1.6   # negatives closer than this are pushed apart even
                     # when the triplet hinge is inactive (collapse guard)
GRAD_CLIP = 5.0      # global gradient-norm clip (unnormalised metric)
LR = 0.03


class EmbeddingNet:
    def __init__(self, seed: int = 0):
        rng = np.random.default_rng(seed)
        s1 = np.sqrt(2.0 / DIM_IN)
        self.W1 = rng.normal(0, s1, (DIM_IN, DIM_H))
        self.b1 = np.zeros(DIM_H)
        # zero-init: the metric starts EXACTLY at the raw z-space metric
        # (B3 behaviour) and the learned component only grows where the
        # triplet loss is active (i.e. where the raw metric fails)
        self.W2 = np.zeros((DIM_H, DIM_M))
        self.b2 = np.zeros(DIM_M)

    # ------------------------------------------------------------------
    @property
    def n_params(self) -> int:
        return int(self.W1.size + self.b1.size + self.W2.size + self.b2.size)

    def forward(self, X: np.ndarray):
        """X: (N, DIM_IN) -> Y: (N, DIM_OUT) = [z, M(z)] (unnormalised)."""
        H1 = X @ self.W1 + self.b1
        H = np.maximum(H1, 0.0)
        M = H @ self.W2 + self.b2
        Y = np.concatenate([X, M], axis=1)
        return Y, (X, H1, H)

    def embed(self, x: np.ndarray) -> np.ndarray:
        Y, _ = self.forward(x.reshape(1, -1))
        return Y[0]

    # ------------------------------------------------------------------
    def _dz_from_triplet(self, Z: np.ndarray, i_a, i_p, i_n):
        """Gradient of the active hinge (triplet + negative-repulsion)
        w.r.t. the embedded vectors."""
        A, P, N = Z[i_a], Z[i_p], Z[i_n]
        dap = float(np.sum((A - P) ** 2))
        dan = float(np.sum((A - N) ** 2))
        loss = 0.0
        g = {i_a: np.zeros_like(A), i_p: np.zeros_like(P),
             i_n: np.zeros_like(N)}
        active = False
        if MARGIN + dap - dan > 0.0:
            loss += MARGIN + dap - dan
            g[i_a] += 2 * (A - P) - 2 * (A - N)
            g[i_p] += 2 * (P - A)
            g[i_n] += 2 * (A - N)
            active = True
        if MARGIN_REPEL - dan > 0.0:
            # repulsion keeps gradients alive at the collapsed fixed point
            loss += MARGIN_REPEL - dan
            g[i_a] += -2 * (A - N)
            g[i_n] += 2 * (N - A)
            active = True
        if not active:
            return None, 0.0
        return g, loss

    def train_step(self, X: np.ndarray, triplets: list[tuple[int, int, int]],
                   lr: float = LR) -> float:
        """One SGD step over (anchor, pos, neg) index triplets."""
        Y, (Xb, H1, H) = self.forward(X)
        gY = np.zeros_like(Y)
        total = 0.0
        n_active = 0
        for (ia, ip, in_) in triplets:
            g, loss = self._dz_from_triplet(Y, ia, ip, in_)
            if g is None:
                continue
            total += loss
            n_active += 1
            for idx, gv in g.items():
                gY[idx] += gv
        if n_active == 0:
            return 0.0
        gY /= n_active
        gX_direct = gY[:, :DIM_IN].copy()
        del gX_direct  # inputs are data, not parameters
        gM = gY[:, DIM_IN:]
        dW2 = H.T @ gM
        db2 = gM.sum(axis=0)
        gH = gM @ self.W2.T
        gH[H1 <= 0.0] = 0.0
        dW1 = Xb.T @ gH
        db1 = gH.sum(axis=0)
        # global gradient-norm clip: unnormalised metrics need it
        gnorm = float(np.sqrt(np.sum(dW2 ** 2) + np.sum(db2 ** 2)
                              + np.sum(dW1 ** 2) + np.sum(db1 ** 2)))
        if gnorm > GRAD_CLIP and gnorm > 0:
            scale = GRAD_CLIP / gnorm
            dW2, db2, dW1, db1 = dW2 * scale, db2 * scale, \
                dW1 * scale, db1 * scale
        self.W2 -= lr * dW2
        self.b2 -= lr * db2
        self.W1 -= lr * dW1
        self.b1 -= lr * db1
        return total / n_active
