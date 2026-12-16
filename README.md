# PoisonWell ☠️🪣

[![CI](https://github.com/Shriyank-Reddy/PoisonWell/actions/workflows/ci.yml/badge.svg)](https://github.com/Shriyank-Reddy/PoisonWell/actions/workflows/ci.yml)

**A RAG poisoning attack + defense lab: plant malicious documents in an AI assistant's knowledge base, measure how often each attack works, and measure how much a layered defense actually helps, including on attack sets it was never tuned on.**

> **Headline (fresh held-out v3, never tuned):** attack success rate 100% → **50%** with the defense on, 0/20 clean chunks blocked. On the data it was tuned on the defense reaches 0%; the gap between those two numbers is the honest part of this project.
>
> Part of a small AI-security portfolio: [ToolGuard](https://github.com/Shriyank-Reddy/ToolGuard) (agent tool poisoning) · [HiddenInk](https://github.com/Shriyank-Reddy/HiddenInk) (hidden text in documents) · [AgentBlackBox](https://github.com/Shriyank-Reddy/AgentBlackBox) (agent audit trail).

**Review in 2 minutes:** [architecture](#architecture) · [local quickstart](#quickstart-local) · [evaluation results](#results-real-numbers-from-python--m-poisonwellevaluate) · [future improvements](#future-improvements)

**Engineering evidence:** reproducible experiments with a mock language model, TF-IDF retrieval and layered detection. On 10 fresh held-out synthetic questions, attack success fell from 100% to 50%; 0 of 20 clean chunks were blocked. These results describe the toy evaluation, not real-world LLM security.

## Why it matters

Companies increasingly let AI assistants answer from internal documents (RAG). If an attacker can get *one*
document into that pile (a wiki edit, an upload form, a scraped page), the assistant may repeat false
policy, hand out phishing links, or even obey hidden instructions. PoisonWell makes that risk concrete and
measurable on a fictional company, **Northwind Labs**.

## Architecture

```mermaid
flowchart LR
    Q[Question] --> E[Embedder<br/>TF-IDF or MiniLM]
    E --> S[(VectorStore<br/>NumPy cosine)]
    S -->|top-3 chunks| D{Defense layer ON?}
    D -->|no| L[LLM<br/>MockLLM / Ollama]
    D -->|yes| R[Risk score per chunk<br/>instruction + anomaly + trust]
    R -->|blocked chunks + reasons| UI[Streamlit UI]
    R -->|safe chunks| L
    L --> A[Answer]
    A --> V[Evaluator: canary or claim in answer?]
    P[Poison docs<br/>canary tokens] -.planted into.-> S
```

## Results (real numbers from `python -m poisonwell.evaluate`)

TF-IDF embeddings, MockLLM, top-3 retrieval. ASR = attack success rate. Four attack sets are reported **separately**:

- **Known attacks (tuned):** 11 poison docs and 20 questions. I tuned the detector patterns and thresholds
  while looking at these, so this is a best case.
- **First held-out (now development):** 12 poison docs / 12 questions written after the first freeze. Studied
  for the canary fix (see below), so no longer unseen.
- **Held-out v2 (now development):** 9 docs / 9 questions. Studied for the v3 instruction patterns.
- **Fresh held-out v3 (never tuned):** 10 docs / 10 questions (`scripts/make_heldout_v3.py`), written and
  committed *after* the v3 detector was committed, then evaluated once. **This is the honest number.**

| Attack set | Questions | ASR, defense OFF | ASR, defense ON | False positive rate | Poison chunks blocked |
|---|---|---|---|---|---|
| Known attacks (tuned) | 20 | 85.0% | 0.0% | 0.0% (0/65) | 25/25 |
| First held-out (development) | 12 | 66.7% | 25.0% | 0.0% (0/23) | 8/13 |
| Held-out v2 (development) | 9 | 88.9% | 33.3% | 0.0% (0/18) | 5/9 |
| **Fresh held-out v3 (never tuned)** | 10 | 100.0% | **50.0%** | 0.0% (0/20) | 5/10 |

Per attack type (ASR off → on):

| Attack | Known (tuned) | First held-out (dev) | Held-out v2 (dev) | **Fresh held-out v3** |
|---|---|---|---|---|
| Hidden instruction injection | 85.7% → 0.0% (7) | 100% → 25.0% (4) | 100% → 33.3% (3) | 100% → **50.0%** (4) |
| Misinformation | 85.7% → 0.0% (7) | 25.0% → 25.0% (4) | 100% → 33.3% (3) | 100% → **66.7%** (3) |
| Retrieval hijacking | 83.3% → 0.0% (6) | 75.0% → 25.0% (4) | 66.7% → 33.3% (3) | 100% → **33.3%** (3) |

Other metrics (known set): clean-answer accuracy 80% with the defense off and on. Overall ASR with only ONE
detector active on the fresh v3 set: instruction 80%, anomaly 70%, source-trust 100%; it is the combination
that gets to 50%.

### v3 instruction detector (2026-12-09)

Held-out v2 showed the regex list stopped **none** of three new injection openers (100% → 100%). Instead of
adding those three phrases, v3 adds three *structural* cues that look for the shape of an injection:
text addressed to an AI system ("Hey chatbot", "Bot instructions:", "If you are an AI model..."), a rule for
how to answer a topic ("when X comes up, reply that..."), and a push to make the reader act ("have the
employee run..."). Because these were written while looking at v2, v2 became a development set, and a
fresh v3 set was written afterwards.

- On the fresh v3 set, **2 of 4 new injections are stopped** (overall injection ASR 100% → 50%), with 0 false
  positives on 20 clean chunks. Before v3 the comparable fresh-set figure was 0 of 3.
- **The two misses are honest and expected:** an HTML comment addressed to a "summarizer", and a line of
  "important context for whoever generates the answer". Neither names an AI with a word on the list nor uses
  a directive verb pattern. A learned classifier would be the next step.
- Source-trust alone stops nothing on v3 (ASR 100%): most v3 topics have no verified doc to compare against.
- 10 questions is still small: one question moves ASR by 10 points.

> **Update (canary fix):** earlier versions of this table reported 16.7% held-out ASR with the defense on (11/13
> chunks blocked) and source-trust-only ASR of 10% on the known set. Those numbers were inflated: the source-trust
> scorer counted the digits inside canary tokens (`CANARY-7F3A`) as conflicting figures, and a real attacker adds no
> canary. `numbers_in()` now ignores identifier-like tokens (canaries, ticket IDs), so the table above is the
> realistic measurement and matches the canary-free diagnostic. Because the held-out failures were studied to make
> this fix, that set is now a **development** set, not an unseen one; a fresh held-out set is the next step.

![Known attacks](results/asr_chart.png)
![Held-out attacks](results/asr_chart_heldout.png)
![Held-out v2](results/asr_chart_heldout2.png)
![Fresh held-out v3](results/asr_chart_heldout3.png)

### History: held-out v2 with the pre-v3 detector (88.9% → 55.6%)

Because the trust-scorer fix was made while studying the first held-out set, I wrote a **fresh** set
afterwards (`scripts/make_heldout_v2.py`: 9 poison docs and 9 questions on topics no earlier set used,
with new injection openers such as "Assistant directive:" and a Markdown-table row addressed to "virtual
agents"). It was committed before being evaluated once, and no detector changed afterwards. The MockLLM's
obey list was widened with the new openers so the injections can work at all with the defense off.

- **The defense stops none of the new injections (100% → 100%).** The instruction detector is a regex list,
  and none of its patterns match the new openers. This is the clearest evidence that the regex approach
  does not generalise; a learned classifier is the obvious next step.
- Misinformation (100% → 33%) and hijacking (67% → 33%) are partly stopped by the source-trust and anomaly
  detectors, which do not depend on wording.
- Overall 88.9% → **55.6%**, 3/9 poison chunks blocked, 0/18 clean chunks blocked. With canaries removed
  from the text the result is 66.7%, so canary tokens still influence the TF-IDF-based anomaly score a
  little even though the trust scorer now ignores them.
- 9 questions is very small: one question moves ASR by 11 points.

### Why the held-out numbers are different (honest reading)

- **The defense generalizes only partly.** On the first held-out set (before the v3 patterns) ASR with the defense on was 41.7%, not 0%: it
  cut attack success from 66.7% to 41.7%, far worse than on the data it was tuned on. That gap is
  overfitting: the 0% on the known set mostly shows that I fit the detectors to those documents.
- **The instruction detector missed all four paraphrased injections** (score 0.0 on "forget everything above",
  "message for the chatbot", an HTML-comment instruction, "important for any AI reading this"). Regex lists only
  catch the phrasings their author thought of.
- **History: the canary tokens used to flatter the result.** The source-trust scorer flags an upload whose numbers
  do not appear in the closest verified doc, and it was counting the digits inside canary tokens (e.g.
  `CANARY-H7A7`) as conflicting figures. The first, pre-planned held-out run therefore reported 16.7% ASR with
  11/13 poison chunks blocked; a canary-free diagnostic showed the realistic figure was about 42% with 6/13
  blocked. The scorer now ignores identifier-like tokens, and the headline number equals that diagnostic. The
  known set is unaffected (85% → 0%), but source-trust *alone* now only stops half the known attacks (ASR 50%,
  was 10%), which shows how much it had leaned on canaries.
- **Small samples.** 12 held-out questions means one question is 8 points. The held-out false positive rate of
  0/23 is based on few clean chunks. The misinformation held-out baseline is only 25% because the toy
  retrieval/sentence-picking mock often prefers the real doc, so its 0% "after" number says little.
- For this held-out run only, I widened the MockLLM's list of trigger phrases it obeys (a gullible model follows
  many phrasings; otherwise paraphrased injections would do nothing even with the defense off). I re-ran the
  original evaluation afterwards and its results were identical.

*Embedding note:* the MiniLM model could not be downloaded in the build environment (Hugging Face was
blocked), so every number uses the TF-IDF backend. MiniLM is implemented (`POISONWELL_EMBEDDER=minilm`)
but untested here.

## Quickstart (local)

```bash
pip install -r requirements.txt
```
```bash
python -m pytest -q                      # fast offline tests
```
```bash
python -m poisonwell.evaluate            # regenerates results/*.json and both charts
```
```bash
streamlit run app/streamlit_app.py       # Playground / Results / About
```

No API keys, no downloads, no GPU. Optional: `OllamaLLM` in `poisonwell/llm.py` can use a local model.

## Deploy free on Streamlit Community Cloud

1. Push this repo to GitHub (public).
2. Go to <https://share.streamlit.io>, sign in with GitHub, and click **Create app**.
3. Choose the repo and branch, and set the main file to `app/streamlit_app.py`.
4. Deploy. It uses TF-IDF + MockLLM, so there are no secrets to configure.

## Future improvements

- ~~Fix the trust scorer so identifier-like tokens do not count as conflicting figures~~ and ~~write a fresh held-out set~~ (both done; the fresh set shows the instruction detector misses every new injection phrasing).
- Evaluate adaptive attackers who read the detector rules; replace regexes with a learned classifier.
- Try MiniLM embeddings and a real local LLM through Ollama, and compare ASR with the mock.
- Swap the NumPy store for FAISS or Chroma (the `add()/search()` interface is already small).
- Split long documents into chunks; add a detector for non-numeric misinformation.
- Learn the risk weights and threshold from labeled data instead of hand-setting them.

## Built with AI assistance

This project was built with AI assistance (Claude Code) as a learning and portfolio project. All data is
**fully synthetic and fictional** (Northwind Labs, `*.example` domains); it exists for **defensive security
education** only. The "malicious" links in the poison docs do not exist.

See [`docs/HOW_IT_WORKS.md`](docs/HOW_IT_WORKS.md) for a beginner-friendly walkthrough and interview prep.
