"""Helpers for the Trotter light-cone notebook.

Transverse-field Ising chain  H = -J sum Z_i Z_{i+1} - h sum X_i,
quenched from |00...0> (all spins up). We track the connected correlation
C(j, t) = <Z_c Z_j> - <Z_c><Z_j> between the centre site c and every site j.
Everything here is measured in the Z basis, so one circuit per time point
gives every two-point correlation at once (works on real hardware too).
"""
from __future__ import annotations

import numpy as np
from scipy.linalg import expm

from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import PauliEvolutionGate
from qiskit.quantum_info import SparsePauliOp, Statevector
from qiskit.synthesis import LieTrotter, SuzukiTrotter


# ---------------------------------------------------------------- model
def tfim_hamiltonian(n: int, J: float = 1.0, h: float = 1.0) -> SparsePauliOp:
    terms = []
    for i in range(n - 1):
        p = ["I"] * n
        p[i] = p[i + 1] = "Z"
        terms.append(("".join(reversed(p)), -J))
    for i in range(n):
        p = ["I"] * n
        p[i] = "X"
        terms.append(("".join(reversed(p)), -h))
    return SparsePauliOp.from_list(terms)


def exact_states(n: int, times, J=1.0, h=1.0):
    """Exact e^{-iHt}|0...0> for each time (diagonalise H once)."""
    H = tfim_hamiltonian(n, J, h).to_matrix()
    w, v = np.linalg.eigh(H)
    c0 = v.conj()[0, :]                      # <E_k|0...0>
    return np.array([v @ (np.exp(-1j * w * t) * c0) for t in times])


def exact_probabilities(n: int, times, J=1.0, h=1.0):
    """Exact Z-basis probability vectors |<x|e^{-iHt}|0>|^2 for each time."""
    return np.abs(exact_states(n, times, J, h)) ** 2


# ---------------------------------------------------------------- circuits
def synthesis(order: int):
    """order=1 -> Lie-Trotter, order=2 -> 2nd-order Suzuki-Trotter."""
    return LieTrotter() if order == 1 else SuzukiTrotter(order=2)


def trotter_circuit(n: int, t: float, steps: int, order: int = 1, J=1.0, h=1.0,
                    measure: bool = False) -> QuantumCircuit:
    qc = QuantumCircuit(n)
    if steps > 0 and t > 0:
        # one Trotter slice of length t/steps, repeated `steps` times
        slice_gate = PauliEvolutionGate(tfim_hamiltonian(n, J, h), time=t / steps,
                                        synthesis=synthesis(order))
        for _ in range(steps):
            qc.append(slice_gate, range(n))
    if measure:
        qc.measure_all()
    return qc


def lean_trotter_circuit(n: int, t: float, steps: int, J=1.0, h=1.0,
                         measure: bool = True, brick: bool = False,
                         reverse: bool = False, flip: bool = False) -> QuantumCircuit:
    """Lie-Trotter written out by hand, with the first ZZ layer removed.

    Starting from |0...0> the first exp(-i dt J ZZ) layer only adds a global
    phase, so it can be dropped. For Z-basis readout this circuit gives exactly
    the same probabilities as Lie-Trotter (and as 2nd-order Suzuki-Trotter),
    with one fewer layer of two-qubit gates.

    brick=True orders each ZZ layer as even bonds then odd bonds. The gates are
    the same and commute, so the ideal output is identical, but the circuit is
    much shallower (the transpiler does not reorder commuting RZZ gates itself).

    flip=True writes each gate as rzz(i+1, i) instead of rzz(i, i+1). RZZ is symmetric, so
    the ideal circuit is identical, but the compiler puts the single-qubit rotations of the
    CZ decomposition on the other qubit of each pair.
    """
    qc = QuantumCircuit(n)
    if steps > 0 and t > 0:
        dt = t / steps
        for k in range(steps):
            if k > 0:
                # brick=False: bonds in order 0-1, 1-2, ... (a "staircase": each gate waits for the previous one)
                # brick=True: even bonds, then odd bonds (same gates, they commute, depth 2 per layer)
                bonds = (list(range(0, n - 1, 2)) + list(range(1, n - 1, 2))) if brick else range(n - 1)
                # reverse=True: staircase from the right end (8-9, 7-8, ...), the mirror image
                if reverse and not brick:
                    bonds = range(n - 2, -1, -1)
                for i in bonds:
                    qc.rzz(-2 * J * dt, *((i + 1, i) if flip else (i, i + 1)))
            for i in range(n):
                qc.rx(-2 * h * dt, i)
    if measure:
        qc.measure_all()
    return qc


def trotter_probabilities(n: int, t: float, steps: int, order: int = 1, J=1.0, h=1.0):
    qc = trotter_circuit(n, t, steps, order, J, h)
    return np.abs(Statevector(qc).data) ** 2


def two_qubit_gate_count(qc: QuantumCircuit, basis=("rz", "sx", "x", "cx")) -> int:
    tq = transpile(qc, basis_gates=list(basis), optimization_level=1)
    return sum(v for k, v in tq.count_ops().items() if k in ("cx", "cz", "ecr"))


# ---------------------------------------------------------------- observables
def _bit_table(n: int) -> np.ndarray:
    """z[x, i] = +1/-1 eigenvalue of Z_i for basis index x (qubit 0 = LSB)."""
    idx = np.arange(2**n)
    bits = (idx[:, None] >> np.arange(n)[None, :]) & 1
    return 1 - 2 * bits


def correlations_from_probs(p: np.ndarray, n: int, centre: int):
    """Return (<Z_j>, connected C(centre, j)) from a probability vector."""
    z = _bit_table(n)
    mz = p @ z                                   # <Z_j>
    zz = p @ (z * z[:, [centre]])                # <Z_c Z_j>
    conn = zz - mz[centre] * mz
    return mz, conn


def probs_from_counts(counts: dict, n: int) -> np.ndarray:
    p = np.zeros(2**n)
    shots = sum(counts.values())
    for key, c in counts.items():
        p[int(key.replace(" ", ""), 2)] += c / shots
    return p


def lightcone(prob_list, n: int, centre: int) -> np.ndarray:
    """Stack C(centre, j) for every time -> array [time, site]."""
    return np.array([correlations_from_probs(p, n, centre)[1] for p in prob_list])


# ---------------------------------------------------------------- hardware layout
def find_line(coupling_edges, length: int):
    """Find a simple path of `length` physical qubits in a coupling graph (DFS)."""
    adj = {}
    for a, b in coupling_edges:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)

    def dfs(path):
        if len(path) == length:
            return path
        for nb in sorted(adj[path[-1]]):
            if nb not in path:
                r = dfs(path + [nb])
                if r:
                    return r
        return None

    for start in sorted(adj):
        r = dfs([start])
        if r:
            return r
    raise ValueError("no line of that length")


# ---------------------------------------------------------------- readout mitigation
def readout_matrices(calib_counts, n: int):
    """Per-qubit 2x2 assignment matrices A_i[read, true] from all-0 / all-1 runs."""
    p0, p1 = (probs_from_counts(c, n) for c in calib_counts)
    z = _bit_table(n)
    one0 = p0 @ ((1 - z) / 2)          # P(read 1 | prepared 0), per qubit
    zero1 = p1 @ ((1 + z) / 2)         # P(read 0 | prepared 1), per qubit
    return [np.array([[1 - a, b], [a, 1 - b]]) for a, b in zip(one0, zero1)]


def mitigate_probs(p: np.ndarray, n: int, mats) -> np.ndarray:
    """Tensored readout-error mitigation: apply A_i^{-1} on every qubit.

    The result is a quasi-probability vector (it can have small negative
    entries). Expectation values computed from it are unbiased.
    """
    t = p.reshape((2,) * n)            # axis k <-> qubit n-1-k (qubit 0 = LSB)
    for q, A in enumerate(mats):
        t = np.moveaxis(np.tensordot(np.linalg.inv(A), t, axes=([1], [n - 1 - q])), 0, n - 1 - q)
    return t.reshape(-1)


def exact_probabilities_sparse(n: int, t_max: float, num: int, J=1.0, h=1.0):
    """Exact |psi(t)|^2 for evenly spaced times 0..t_max, via sparse expm_multiply."""
    from scipy.sparse.linalg import expm_multiply
    H = tfim_hamiltonian(n, J, h).to_matrix(sparse=True)
    psi0 = np.zeros(2**n, complex)
    psi0[0] = 1
    states = expm_multiply(-1j * H, psi0, start=0, stop=t_max, num=num, endpoint=True)
    return [np.abs(s) ** 2 for s in states]


# ---------------------------------------------------------------- noise-aware layout
def errors_from_target(backend):
    """CZ error per coupled pair and readout error per qubit, from a backend's Qiskit Target.

    For an IQM Resonance backend these come from IQM's calibration quality metrics
    (error = 1 - fidelity). Missing values are filled with the median.
    """
    t = backend.target
    cz = {tuple(sorted(k)): (p.error if p is not None else None) for k, p in t["cz"].items()}
    ro = {k[0]: (p.error if p is not None else None) for k, p in t["measure"].items()}
    return _fill(cz), _fill(ro)


def errors_from_fake(fake):
    """Same, read from the error profile of an IQM fake backend (e.g. IQMFakeGarnet)."""
    ep, names = fake.error_profile, list(fake.architecture.qubits)
    idx = {q: i for i, q in enumerate(names)}
    cz = {tuple(sorted((idx[a], idx[b]))): e for (a, b), e in ep.two_qubit_gate_depolarizing_error_parameters["cz"].items()}
    ro = {idx[q]: (d["0"] + d["1"]) / 2 for q, d in ep.readout_errors.items()}
    return cz, ro


def _fill(d):
    vals = [v for v in d.values() if v is not None]
    if not vals:
        return {k: 0.0 for k in d}
    med = float(np.median(vals))
    return {k: (med if v is None else float(v)) for k, v in d.items()}


def line_cost(line, cz_err, ro_err, cz_per_edge):
    """Expected number of errors along a chain: CZ errors (each edge used cz_per_edge times) + readout."""
    return (cz_per_edge * sum(cz_err[tuple(sorted(e))] for e in zip(line, line[1:]))
            + sum(ro_err.get(q, 0.0) for q in line))


def best_line(cz_err, ro_err, length: int, cz_per_edge: int):
    """Exhaustive branch-and-bound search for the chain of `length` qubits with the lowest line_cost."""
    adj = {}
    for a, b in cz_err:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    best = [np.inf, None]

    def dfs(path, cost):
        if cost >= best[0]:
            return
        if len(path) == length:
            best[:] = [cost, list(path)]
            return
        for nb in adj[path[-1]]:
            if nb not in path:
                c = cost + cz_per_edge * cz_err[tuple(sorted((path[-1], nb)))] + ro_err.get(nb, 0.0)
                dfs(path + [nb], c)

    for s in sorted(adj):
        dfs([s], ro_err.get(s, 0.0))
    return best[1], best[0]


# ---------------------------------------------------------------- bootstrap (shot noise)
def _mitigate_batch(P: np.ndarray, n: int, inv_mats: np.ndarray) -> np.ndarray:
    """Apply per-qubit inverse assignment matrices to a batch of distributions.

    P: (B, 2**n); inv_mats: (B, n, 2, 2) or (n, 2, 2). Qubit 0 is the least significant bit.
    """
    B = P.shape[0]
    if inv_mats.ndim == 3:
        inv_mats = np.broadcast_to(inv_mats, (B,) + inv_mats.shape)
    T = P.copy()
    for q in range(n):
        T = T.reshape(B, 2 ** (n - 1 - q), 2, 2 ** q)
        T = np.einsum("bij,bxjy->bxiy", inv_mats[:, q], T)
    return T.reshape(B, -1)


def _calib_inverses(calib_counts, n, rng=None, B=None):
    """Per-qubit inverse assignment matrices from all-0 / all-1 counts (resampled if rng is given)."""
    z = _bit_table(n)
    p0, p1 = (probs_from_counts(c, n) for c in calib_counts)
    s0, s1 = (sum(c.values()) for c in calib_counts)
    if rng is None:
        P0, P1 = p0[None], p1[None]
    else:
        P0 = rng.multinomial(s0, p0, size=B) / s0
        P1 = rng.multinomial(s1, p1, size=B) / s1
    a = P0 @ ((1 - z) / 2)                         # (B, n) P(read 1 | 0)
    b = P1 @ ((1 + z) / 2)                         # (B, n) P(read 0 | 1)
    A = np.stack([np.stack([1 - a, b], -1), np.stack([a, 1 - b], -1)], -2)   # (B, n, 2, 2) [read, true]
    return np.linalg.inv(A)


def bootstrap_errors(counts, ref, n: int, centre: int, B: int = 2000, seed: int = 0,
                     calib_counts=None, side_sites: int = 2, late: int = 3):
    """Bootstrap the shot noise of one hardware run.

    Each circuit's bitstrings are resampled as whole bitstrings (multinomial on the observed
    distribution), so correlations between qubits are kept. If calib_counts is given, the
    calibration shots are resampled too and readout mitigation is applied to every replicate.

    Returns dict with arrays of length B: 'err' (mean |ΔC| over time and off-centre sites),
    'left' and 'right' (mean C over the last `late` times and `side_sites` sites on each side).
    """
    rng = np.random.default_rng(seed)
    z = _bit_table(n)
    zc = z * z[:, [centre]]
    off = [j for j in range(n) if j != centre]
    inv = _calib_inverses(calib_counts, n, rng, B) if calib_counts is not None else None
    LC = np.empty((B, len(counts), n))
    for k, c in enumerate(counts):
        shots = sum(c.values())
        P = rng.multinomial(shots, probs_from_counts(c, n), size=B) / shots
        if inv is not None:
            P = _mitigate_batch(P, n, inv)
        mz, zz = P @ z, P @ zc
        LC[:, k] = zz - mz[:, [centre]] * mz
    ref = np.asarray(ref)
    return {"err": np.abs(LC - ref[None])[:, :, off].mean(axis=(1, 2)),
            "left": LC[:, -late:, centre - side_sites:centre].mean(axis=(1, 2)),
            "right": LC[:, -late:, centre + 1:centre + 1 + side_sites].mean(axis=(1, 2))}


def ci95(x):
    return np.percentile(x, [2.5, 97.5])


def bootstrap_errors_sparse(counts, ref, n: int, centre: int, B: int = 2000, seed: int = 0):
    """Same as bootstrap_errors (without readout mitigation), but works on the observed
    bitstrings only, so it also fits in memory for 20 qubits."""
    rng = np.random.default_rng(seed)
    off = [j for j in range(n) if j != centre]
    LC = np.empty((B, len(counts), n))
    for k, c in enumerate(counts):
        keys = list(c)
        shots = sum(c.values())
        idx = np.array([int(key.replace(" ", ""), 2) for key in keys])
        zk = 1 - 2 * ((idx[:, None] >> np.arange(n)[None, :]) & 1)          # (k, n), qubit 0 = LSB
        W = rng.multinomial(shots, np.array([c[key] for key in keys]) / shots, size=B) / shots
        mz, zz = W @ zk, W @ (zk * zk[:, [centre]])
        LC[:, k] = zz - mz[:, [centre]] * mz
    return {"err": np.abs(LC - np.asarray(ref)[None])[:, :, off].mean(axis=(1, 2))}
