# Improvements: 2026-12-09 (branch `auto-improve-2026-12-09`)

Tests: 15 → **18**, all passing locally. ruff configured and clean.
No CI workflow was added, because this repo's CLAUDE.md says "no ... CI". Remove that rule if you want one; the workflow used in the other repos would drop in unchanged.

## Fixes
- **Canary-inflated results (a correctness bug in the headline number).** The source-trust scorer counted digits inside canary tokens (`CANARY-7F3A`) and ticket IDs as "conflicting figures", which flattered the held-out result (16.7% attack success rate with the defense on). `numbers_in()` now ignores identifier-like tokens. The realistic first-held-out figure is **41.7%**, matching the old canary-free diagnostic. The known set is unchanged (85% → 0%).
- `OllamaLLM` raises a clear `RuntimeError` when Ollama is unreachable or replies unexpectedly.
- Explicit UTF-8 reads; ruff config (`pyproject.toml`) and import cleanup.

## Detection evaluation, following the repo's own rule 6 (detector changed → fresh held-out)
- The first held-out set is now labelled a development set.
- A **fresh held-out set** (`scripts/make_heldout_v2.py`: 9 poison docs and 9 questions on topics no earlier set used, with new injection phrasings) was committed before being evaluated once. `evaluate.py` reports it as a third, separate block (`results/heldout2_results.json`, `asr_chart_heldout2.png`).
- **Honest result:** attack success rate 88.9% → **55.6%** with the defense on, 0/18 false positives. The regex instruction detector stops **none** of the new injections (100% → 100%). The README says so plainly.
- The MockLLM obey list gained the three new injection openers (same documented practice as the first held-out set), so injections can work at all when the defense is off.

## Not done / known issues
- No CI (see above). Streamlit app not run.
- The instruction detector is a regex list and does not generalise to new phrasings; the fresh set shows this clearly.

## Top 3 next steps
1. Replace or augment the regex instruction detector with a small learned classifier (TF-IDF + logistic regression, as in ToolGuard and HiddenInk), trained on separate data, then write a v3 fresh set.
2. Make the anomaly detector canary-independent too: the canary-free diagnostic on the fresh set (66.7%) still differs from the headline (55.6%).
3. Run the evaluation with a real local model through Ollama (and MiniLM embeddings) to show the attack success rate against something other than the deliberately gullible MockLLM.
