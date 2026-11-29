# Watching a Light Cone on a Quantum Computer

**Qiskit Fall Fest 2026 (QuantumGrad) hackathon · Building Blocks track · BasQ *Trotterization* challenge, beginner level**

![Correlation light cone: exact, and on IQM Garnet with three orders of the same gates](results/hero.png)

*Exact light cone, then three runs on IQM Garnet with the same gates on the same qubits, only executed in a different order (notebook §6d). Hardware results created using IQM Resonance.*

## The problem
Kick a chain of quantum spins and the disturbance spreads out at a finite speed. Correlations fill a **light cone** in space-time. Reproducing that cone is a simple, visual test of whether a quantum simulation can be trusted. A Trotter step that is too coarse smears the cone. A circuit too deep for the hardware drowns it in noise.

The BasQ beginner challenge asks for four things on the transverse-field Ising chain: correlations, Trotter step size, accuracy vs depth, and higher-order Trotter. This project does all four and then asks practical questions of its own:

> **On real, noisy hardware, how many Trotter steps should you take, and what actually limits the result?**

## What we found
Hardware numbers are readout-mitigated mean $|\Delta C|$ against the exact cone (lower is better), from 1000 shots per circuit. Intervals are 95 % bootstrap intervals for **shot noise only** (§6e).

| | Finding | Where |
|---|---|---|
| 1 | A 10-spin quench of the critical TFIM ($J=h=1$) from $\lvert 0\dots0\rangle$ gives a clear **light cone** in the connected correlation $C_j(t)=\langle Z_cZ_j\rangle-\langle Z_c\rangle\langle Z_j\rangle$. Its front moves at about 3.7 sites per unit time, inside the quasiparticle bound $2v_{\max}=4$. | notebook §2 |
| 2 | **Lie-Trotter is secretly 2nd order here.** If you start from a Z product state and read out in Z (how hardware measures), 1st-order Lie-Trotter and 2nd-order Suzuki-Trotter give *identical* probabilities (checked to ~1e-16). Error slopes: 2.02 (Lie) and 2.02 (Suzuki) for Z correlations, 0.96 vs 2.03 for a Y observable. **The order depends on what you measure.** | §3 |
| 3 | So Suzuki costs about 2× the two-qubit gates for no gain. A **lean Lie circuit** drops the redundant first ZZ layer: 198 CX vs 216 (Lie) vs 410 (Suzuki) for max \|ΔC\| < 0.02 at T = 2. | §4 |
| 4 | With **IQM's own noise model** (`IQMFakeGarnet`), the Trotter error has a **flat-bottomed sweet spot**: it drops fast until Δt ≈ 0.4, stays flat (within the ~0.01 run-to-run spread of the simulation) down to Δt ≈ 0.2, then rises. Take the cheapest step on the flat bottom (4–5 steps for T = 1.5–2). | §5 |
| 5 | **The light cone shows up on real IQM hardware** (IQM Garnet, 9 circuits, up to 126 CZ): mean \|ΔC\| = 0.042, close to the noise model's ≈0.04. The shot-noise floor alone (a perfect device measured with 1000 shots) would be 0.018. The right half of the cone was weaker than the left, by more than in the exact cone (which has a small left/right difference of its own because the chain is even). | §6 |
| 6 | **Readout is not the main problem.** Readout errors in our own calibration job are 0.5–4.5 % per qubit; mitigating them moves the error from 0.044 to 0.042. | §6b |
| 7 | **The gate order changes the result, even at the same depth, although mathematically it cannot.** The ZZ gates in a layer commute, so every order gives exactly the same ideal output (checked to 1e-17); any difference on hardware comes from the device. Our ZZ layer applied the commuting bonds as a *staircase* (0–1, then 1–2, …). On the same qubits we compared: **brickwork** order (even bonds, then odd; depth 58 instead of 86): **0.042 → 0.029, difference −0.013, 95 % CI [−0.021, −0.006]**. The **reversed staircase** (8–9, then 7–8, …; *same* depth 86 and gate count): **0.032, difference −0.010, CI [−0.018, −0.003]**. Brickwork vs reversed staircase: −0.003, CI [−0.010, +0.004]: **both improved on the original staircase, but we cannot rank them.** IQM's noise model predicts no difference between these orders. | §6d, §6e |
| 8 | **Choosing qubits by the published calibration data did not help.** A chain chosen to minimise expected CZ and readout errors scored 0.044 vs 0.042, difference CI [−0.005, +0.010]. | §6d, §6e |
| 9 | **Shot noise vs device drift.** The only repeated condition (same staircase, same qubits, hours apart) agrees in mean \|ΔC\| (+0.0003, CI [−0.007, +0.008]) but its left/right asymmetry changed by +0.07, CI [+0.01, +0.13]: the device drifted beyond shot noise. (Single-run asymmetries are reported as residuals from the exact cone, which has +0.04 of its own because the chain is even; in this difference of two runs the exact value cancels.) All other conditions ran once, so differences between conditions may include drift. | §6e |
| 10 | **A 20-spin light cone on IQM Emerald (54 qubits)**, checked against an exact $2^{20}$-dimensional reference (266 CZ). With the staircase order only the front of the cone survives (at $t = 2.4$, 3 sites out: C = 0.02 vs exact 0.12). With **brickwork order on the same qubits, the outer tail comes back** (0.11 vs 0.12) and raw mean \|ΔC\| drops 0.045 → 0.028 (−38 %, 95 % CI of the difference [−0.023, −0.013]). This run's readout-calibration job failed on the IQM side, so both orders are compared without readout mitigation. | §6c |
| 11 | **Mirroring the layout splits the effect in two.** Three Garnet jobs run back to back: the original L→R staircase again as a same-session reference (0.044; agrees with the first run, +0.001, CI [−0.006, +0.009]), and L→R and R→L with the chain placed in reverse on the same qubits. **The size of the error follows the gate order in site labels:** L→R is worse on both layouts (mirrored L→R − mirrored R→L = +0.013, CI [+0.009, +0.023]; mirrored L→R vs reference −0.003, CI [−0.010, +0.005]), so "the same physical qubits wait the same way" does not explain it. **The weak side follows the physical qubits:** the asymmetry residual flips from +0.065 (CI [+0.023, +0.107]) to −0.047 (CI [−0.088, −0.006]). A repeat of all four (layout × order) in one session reproduced the mirrored results (+0.001, CI includes 0). | §6g, §6h |
| 12 | **Moving the measured centre does not flip the effect.** The circuits do not depend on which site is the centre, so we reanalysed every run with centres 2–7. In 18 same-session comparisons L→R is never better than R→L (12 worse with CI excluding 0, 6 not distinguishable). The idea that the effect comes from the centre sitting right of the middle is not supported. | §6h |
| 13 | **The compiler places single-qubit rotations differently for each order.** `rzz(a, b)` is compiled with its rotations on qubit `b`. In L→R order each qubit gets a π/2 rotation *before* its long wait; in R→L order it waits close to \|0⟩. Writing every gate as `rzz(i+1, i)` (same operator, same CZ schedule, identical ideal output) **made R→L worse on hardware** (0.026 → 0.035, +0.009, CI [+0.003, +0.016]) and L→R better (0.036 → 0.031, −0.005, CI [−0.012, +0.002], not significant). The asymmetry followed the flip as well. Our hypothesis: qubits that wait in superposition dephase. Not measured directly. | §6i, §6j |

![20-spin light cone on IQM Emerald: exact, staircase order, brickwork order](results/lightcone_n20.png)

### Confirmed vs suspected
**Confirmed (within the limits above):** on IQM Garnet, the execution order of the same commuting ZZ gates changes the measured light cone, even at fixed depth, although the ideal output is identical for every order; brickwork and the reversed staircase both improved on the original staircase, and we cannot rank the two; IQM's noise model does not predict it; calibration-based qubit choice gave no measurable gain. On IQM Emerald (20 spins), brickwork order also beats the staircase and recovers the outer tail of the cone. With a mirrored layout on Garnet, L→R is still worse than R→L, for every choice of measured centre. Swapping the two qubits inside each `rzz` (same operator, same CZ schedule) made R→L worse on hardware.

**Not established:**
* **How much of brickwork's gain comes from the shorter depth and how much from the order.** Our data cannot split the two.
* **The physical cause.** Two hypotheses were ruled out: "only *which physical qubits* wait" (mirror test, §6g) and "the centre sits right of the middle" (§6h). The current hypothesis is that qubits which receive their π/2 rotation *before* a long wait dephase in superposition (§6i–6j). The flip test supports it for R→L but is not significant for L→R, it is one session, and it does not explain why the mirrored L→R run had its left side weak. We did not check when the device applies single-qubit gates, nor measure dephasing directly.
* **Repeatability.** Apart from the L→R staircase on the original chain (run three times; the error level agreed each time), every condition was run once. The mirrored L→R run and the earlier R→L run have the same physical schedule but differ by +0.009 (CI excludes zero); they were hours apart, so drift may contribute.

## Why this could matter: the light cone as a hardware health check
The ideal light cone is known exactly and has a simple shape: sharp-edged, opening at a fixed speed, symmetric up to a small, exactly known boundary effect. That makes it a sensitive picture of what goes wrong. Here, a distorted cone, and a comparison of a few gate orders on the *same* qubits, revealed an effect that neither the published calibration values nor the official noise model predicted.

This suggests a possible use: **a light-cone circuit, run in a few gate orders, as a diagnostic probe for hidden noise in a device**, for example which qubits are hurt by waiting. It needs only Z-basis bitstrings and can be checked against an exact answer up to about 20 qubits. This is a possibility, **not an established method**. It would need repeated runs, the idle-time control above, comparison with dedicated characterisation methods (idle-error and crosstalk benchmarks), and tests on more devices.

## Quantum approach
* Hamiltonian $H=-J\sum Z_iZ_{i+1}-h\sum X_i$ as a `SparsePauliOp`. Time evolution with `PauliEvolutionGate` + `LieTrotter` / `SuzukiTrotter(order=2)`, and a hand-written lean Lie-Trotter circuit (`rzz` + `rx` layers, first ZZ layer removed).
* Exact reference by diagonalising $H$ ($2^{10}$-dimensional), and sparse `expm_multiply` for 20 spins.
* All correlations come from **Z-basis bitstrings**, one circuit per time point, so the same analysis code runs on statevectors, noisy simulation and hardware counts.
* Noise study: `IQMFakeGarnet` (IQM's noise model in `iqm-client`, native gates `r` + `cz`). The chain is placed on a line of connected qubits, so no SWAPs are needed (as the BasQ notes suggest; a 1-D chain fits SWAP-free on heavy-hex devices too).
* Gate order: `lean_trotter_circuit(..., brick=True)` (even bonds, then odd), `reverse=True` (staircase from the other end) and `flip=True` (each gate written as `rzz(i+1, i)`). The notebook counts idle layers per qubit in the compiled circuits.
* Noise-aware layout: `pick_line.py` scores every chain of coupled qubits with IQM's live CZ and readout fidelities (`get_backend(use_metrics=True)`). The calibration values themselves are **not** in this repository (see Data below).
* Readout-error mitigation: per-qubit 2×2 assignment matrices from an all-0 / all-1 calibration job, inverted qubit by qubit (tensored mitigation).
* Statistics: bootstrap over whole bitstrings (multinomial resampling per circuit, keeping correlations between qubits), calibration shots resampled too, 4000 replicates, basic (bias-corrected) intervals for the error metric, which is biased upward by shot noise (about +0.005; the notebook also prints the bias-corrected estimate). A coverage check on simulated data (§6e) gives 93–97 % coverage for the differences between runs, which carry the conclusions, and 91 % for single-run intervals, which are therefore slightly too narrow.

## How to run
```bash
pip install -r requirements.txt
jupyter lab trotter_lightcone.ipynb      # runs end to end on a laptop in a few minutes, no account needed
```
All hardware results are cached in `results/`, so the notebook needs no account. To re-run on hardware (IQM Resonance account and API token needed):
```powershell
$env:IQM_TOKEN = "<token from the Resonance dashboard>"
python run_on_iqm.py --qc garnet --dry-run      # transpile only, shows CZ counts
python run_on_iqm.py --qc garnet                # first 10-spin run -> results/iqm_hardware.json
python run_extra.py --qc garnet --calib-only --layout-from results/iqm_hardware.json --out results/iqm_calib_garnet.json
python run_extra.py --qc garnet --layout 0,1,4,3,2,7,8,9,10,5 --out results/iqm_hardware_oldline_rerun.json
python run_extra.py --qc garnet --layout 0,1,4,3,2,7,8,9,10,5 --brick --out results/iqm_hardware_oldline_brick.json
python run_extra.py --qc garnet --layout 0,1,4,3,2,7,8,9,10,5 --reverse --out results/iqm_hardware_oldline_reverse.json
python run_extra.py --qc garnet --layout 0,1,4,3,2,7,8,9,10,5 --out results/iqm_hardware_oldline_ref2.json             # same-session reference
python run_extra.py --qc garnet --layout 5,10,9,8,7,2,3,4,1,0 --out results/iqm_hardware_mirror.json                   # mirrored layout
python run_extra.py --qc garnet --layout 5,10,9,8,7,2,3,4,1,0 --reverse --out results/iqm_hardware_mirror_reverse.json
# §6h: results/iqm_s3_{orig,mirror}_{lr,rl}.json, the same four commands (with/without --reverse) in one session
# §6j flip test, e.g.:
python run_extra.py --qc garnet --layout 0,1,4,3,2,7,8,9,10,5 --flip --out results/iqm_s4_lr_flip.json
python pick_line.py --qc garnet --n 10 --compare results/iqm_hardware.json      # prints the best-calibrated chain
python run_extra.py --qc garnet --layout <chain printed above> --out results/iqm_hardware_bestline.json
python run_extra.py --qc emerald --n 20 --dt 0.3 --tmax 2.4 --out results/iqm_hardware_n20.json
python run_extra.py --qc emerald --layout 0,1,5,4,3,2,8,7,15,14,22,23,24,16,17,9,10,11,12,6 --n 20 --dt 0.3 --tmax 2.4 --brick --out results/iqm_hardware_n20_brick.json
```

Files: `trotter_lightcone.ipynb` (main notebook, outputs saved) · `lightcone.py` (model, circuits, observables, readout mitigation, bootstrap) · `run_on_iqm.py`, `run_extra.py` (hardware jobs) · `fetch_job.py` (re-download a finished job by id) · `pick_line.py`, `qubit_coherence.py` (read IQM calibration data locally) · `results/` (figures, raw counts, cached data).

**Data.** `results/` holds the raw measurement counts of our own jobs (including our own readout-calibration jobs). Per IQM Resonance's terms of use, users own the content and results of their own jobs, and results are shared here with the attribution "created using IQM Resonance". The same terms treat the operation and performance of IQM Resonance as IQM's confidential information, so the device calibration values read by `pick_line.py` and `qubit_coherence.py` are written to a git-ignored `private/` folder and are not published. As a safeguard, `tools/check_no_calibration.py` runs as a git pre-commit hook (`python tools/check_no_calibration.py --install`) and refuses any commit that adds calibration-data files or keys.

## What we would do next
* **Test the hypothesis.** Repeat the flip test in several sessions; insert delays on qubits waiting near \|0⟩ vs in superposition to measure idle dephasing directly; check when the device applies single-qubit gates.
* **Fix it in the compiler.** If confirmed, a simple rule (give the rotations to the qubit that does not wait, or schedule single-qubit gates as late as possible) should recover most of the gain without changing the depth.
* **Schedule first, then mitigate.** Avoid the L→R staircase (brickwork and the reversed staircase both did better; we cannot rank them), repeat the sweet-spot scan *on hardware* (the noise model misses the order effect, so the hardware sweet spot may differ), and add zero-noise extrapolation.
* **Bigger and harder.** Longer chains on IQM Emerald with brickwork order, and the kicked (Floquet) Ising model. The Lie ≡ Suzuki identity from §3 still gives a free consistency check there.

## AI assistance (disclosure)
This project was built with heavy AI assistance. Here is who did what.
* **Human (team member):** entered the hackathon and chose the Building Blocks track. Set up the IQM Resonance account, generated the API token, checked the credit balance and approved every hardware run (the jobs ran from their own machine and account; the AI typed the commands into that terminal, and the token never passed through the AI). Chose the IQM Garnet device and asked for the readout-mitigation and 20-spin follow-ups. Consulted three other AIs (Gemini, ChatGPT, Sakana AI's Fugu) for independent critique and decided which ideas to act on. Made the final calls on how to finish: **first stop issuing hardware jobs and analyse the existing data; then, with free credits and time left, run the mirrored-layout experiment with a same-session reference (and not the idle-time control), and afterwards suggested trying a measured centre away from the middle, which led to the centre reanalysis, a same-session 2×2 repeat, and the flip test; avoid overclaiming (bootstrap intervals, separating confirmed facts from hypotheses, not splitting brickwork's gain into depth vs order); and emphasise the light cone's possible use as a hardware diagnostic.**
* **AI (Claude, Anthropic, via Claude Code):** read the challenge notebooks, proposed the light-cone framing and the "noise sweet spot" question, wrote all the code and the notebook, ran the simulations and hardware jobs on the human's approval, found the Lie ≡ Suzuki identity numerically, found the staircase gate order while testing why calibration-based qubit choice did not help, found the compiler's placement of single-qubit rotations and designed the flip test, implemented the bootstrap analysis, checked IQM Resonance's terms of use, and drafted this README.
* **AI (Google Gemini):** reviewed the repository. It flagged that an earlier README overstated a "zero SWAPs on IQM vs heavy-hex" advantage (removed) and suggested calibration-based qubit selection (tested: finding 8). It also analysed idle times in the compiled circuits; Claude re-measured them in the notebook. Its other suggestions (2-D lattice comparison, zero-noise extrapolation) were not carried out.
* **AI (ChatGPT, OpenAI):** in discussion with the team member, proposed the reversed staircase as a control experiment (finding 7).
* **AI (Sakana AI, Fugu):** discussed the results with the team member and contributed four ideas.
  * *Adopted:* computing statistical confidence intervals by bootstrap (§6e); paying attention to how circuit depth relates to error (we report depths for every order, compare the two staircases at equal depth, and do not split brickwork's gain into depth vs order); and the idea of using the light cone as a hardware diagnostic probe (stated as a possibility in §8 and above, not as an established method).
  * *Run later (finding 11):* the mirrored-layout experiment.
  * *Left as a next experiment (not run):* a control that matches idle times between gate orders.
  * *Final review, adopted:* report left/right asymmetry as a residual from the exact cone (the chain is even, so the exact cone is not perfectly symmetric); do not claim brickwork beats the reversed staircase (their difference includes zero); state explicitly that commuting gates give an identical ideal output, in contrast with the hardware result.
  * *Final review, not adopted (not supported by our data or not generally true):* a split of the gain into "77 % from order"; the claim that a depolarizing noise model can never depend on gate order; the claim that readout errors cancel in relative comparisons.
* All numbers in this README come from the executed notebook in this repository.

## Credits
Challenge material: B. Tirado, *Simulating Quantum Dynamics: The Transverse-Field Ising Model*, BasQ Qiskit Fall Fest 2026 (CC BY 4.0 / Apache-2.0). Hardware results created using IQM Resonance. Built with [Qiskit](https://www.ibm.com/quantum/qiskit), [Qiskit Aer](https://github.com/Qiskit/qiskit-aer) and [IQM Client](https://docs.iqm.tech/). Code in this repository: Apache License 2.0.
