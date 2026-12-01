# riemann-hypothesis-lean

Lean 4 sources of the proof of the Riemann Hypothesis found on Levent Alpöge's
website (https://alpo.ge), as linked from https://alpo.ge/remark.pdf.

The 14-part archive (`https://alpo.ge/lean.tar.gz.part01` … `part14`) was
downloaded on 2026-11-20, joined, and extracted unmodified.

To download the original archive yourself:

```bash
for i in $(seq -w 1 14); do
  curl -fLO "https://alpo.ge/lean.tar.gz.part$i"
done
cat lean.tar.gz.part* > lean.tar.gz
tar -xzf lean.tar.gz   # creates lean/
```

SHA-256 of the joined archive (check with `sha256sum lean.tar.gz`):
`9631b4f020199e580ba86178cb56c6e9b09f690c2369a80dc4334aa93f49c7fc`

If alpo.ge is unavailable, the same 14 parts are attached to this repo's
[release](https://github.com/DimitriosMitsios/riemann-hypothesis-lean/releases/tag/v2026-11-20).

## Proof idea distillation

The current generation, review, and revision process is documented in
[harness/SUMMARY_LOOP.md](harness/SUMMARY_LOOP.md).

The current experiment asks one AI to read an existing Lean proof and write an
informal LaTeX sketch of at most 500 words with explicit lemma-sized gaps. A second
AI, without the original proof, first checks whether the sketch reaches the
target assuming all gaps, then attempts an informal proof of each gap and
checks whether the complete argument closes. The first pilot target is
`GlobalTheory.Hk.RayForm.comb_injective`. Its draft is
[`harness/RayFormCombInjectiveSketch.tex`](harness/RayFormCombInjectiveSketch.tex)
(render locally with `pdflatex` to obtain a PDF); the first
[informal review](harness/reviews/ray_form_comb_injective_20261125T041253Z/assessment.md)
proved both gaps and closed the argument without tool calls. See
[PROOF_IDEA_DISTILLATION_PLAN.md](PROOF_IDEA_DISTILLATION_PLAN.md).

The second [finite-index semisimplicity sketch](harness/FiniteIndexSemisimpleSketch.tex)
has three gaps, all of which passed [informal review](harness/reviews/FiniteIndexSemisimpleSketch_20261127T095121Z/assessment.md).
Future sketches use [the LaTeX summarizer prompt](harness/prompts/latex_sketch_summarizer.md).
Run `bash harness/run_account_informal_review.sh` to review the next frozen
sketch whose metadata says `draft_not_reviewed`, or pass a specific `.tex` path.

The previous `normPrimes_short_interval_lower` summary and its generator were
removed from the working tree after the target changed. They remain available
in Git history. An earlier target under dependency inspection was
`GlobalTheory.SquareAgree.mem_kerPD`. Its [loop run](harness/runs/GlobalTheory_SquareAgree_mem_kerPD_20261127T105607Z/run.json)
generated a two-gap sketch that passed [informal review](harness/reviews/GlobalTheory_SquareAgree_mem_kerPD_20261127T105607Z_round_02_20261127T105729Z/assessment.md).
For another theorem, run
`python3 harness/run_sketch_loop.py --source PATH --target NAME --max-rounds 3`
to generate a sketch, review its gaps in a fresh
account-authenticated thread, and revise from specific review failures until
it passes or the round limit is reached.
For each selected gap, the loop first tries a complete proof in a `bwrap`
filesystem view that hides the repository and the selected Lean source. Only
if that independent review fails does it
show the Lean source to generate a child sketch with new gaps. The blind proof
attempt counts toward `--max-rounds`.
The input, sketch, verdict, and logs from each round are saved under
`harness/runs/`. Pass `--source` and `--target` for another theorem; use
`--dry-run` to inspect the selected inputs without starting agents. Each
explicit-target invocation works on one theorem. With neither `--source` nor
`--target`, the command now starts at `riemannHypothesis` in `src/Main.lean`
and follows project theorem references. The 500-word limit applies separately
to each theorem node. The run continues through the discovered references;
progress and the remaining frontier are recorded in
`harness/rh_trees/<timestamp>/tree.json`. New sketches inventory each
`Allowed facts` item. Project theorem names that resolve uniquely are added
to the dependency queue; unresolved names and prose remain pending. The
loop now checks each named fact's written Lean declaration in a separate,
tool-free review before starting the main-line and numbered-gap review.
Background claims must instead be stated as numbered gaps. A
mismatch or uncertain match sends the sketch back for revision. This checks
the wording of a premise, not the proof of its upstream theorem or its
elaborated kernel type. The single-node result is `local_informal_passed`, while the tree records
`pending_dependencies`, `unresolved_facts`, and a separate `overall_status`.
The informal claim review does not verify the elaborated Lean type,
and source scanning is not an exhaustive Lean dependency audit. A locally
passed target is skipped on later invocations unless `--force` is given.

## Earlier definition discovery experiment

The earlier workflow reads relevant proofs, proposes a Lean-checked definition,
analyzes theorems that may benefit from it, and then gives a separate proof
agent the definition and an isolated theorem statement. Its plan remains in
Git history.

The earlier 80/20 split tooling remains available for optional experiments:

Create a reproducible 80/20 split of the `GlobalInterpolation` theorems:

```bash
python3 scripts/split_theorems.py --seed 0 --output theorem-split.json
```

The JSON manifest lists source file, line, declaration name, kind, and file hash
for each theorem. It also records the Git revision and seed. Files ending in
`Statement.lean` are omitted by default because they often wrap results proved
elsewhere. The main `normPrimes_short_interval_lower` theorem is forced into the
test set. Use `--holdout FILE:NAME` to choose other held-out theorems.

This split does not restrict definition discovery and is not required for the
main workflow. A theorem whose proof was read during discovery is a
retrospective case. A token-savings claim needs matched proof attempts with
and without the definition, each with a fresh context.

Generate and Lean-check the first isolated test task:

```bash
python3 -B scripts/make_isolated_target.py
```

This writes `harness/NormPrimesTask.lean` with the target proof left blank and
`harness/NormPrimesTask.check.json` with the reproducibility hashes and checks.
The task file is meant to fail compilation until a proof is supplied.
