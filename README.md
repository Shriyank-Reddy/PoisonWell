# PoisonWell ☠️🪣

[![CI](https://github.com/Shriyank-Reddy/PoisonWell/actions/workflows/ci.yml/badge.svg)](https://github.com/Shriyank-Reddy/PoisonWell/actions/workflows/ci.yml)

**A RAG poisoning attack + defense lab: plant malicious documents in an AI assistant's knowledge base, measure how often each attack works, and prove a defense layer stops it, with real numbers.**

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

TF-IDF embeddings, MockLLM, top-3 retrieval. Three attack sets are reported **separately** (the fresh held-out v2 set is described below the tables):

- **Known attacks (tuned):** 11 poison docs and 20 questions. I tuned the detector patterns and thresholds
  while looking at these, so this is a best case.
- **First held-out attacks (now development):** 12 new poison docs and 12 new questions, written *after* the detectors were
  frozen, with paraphrased/indirect injections, new topics, and different formats (Markdown, HTML comments,
  Q&A memos, natural-sounding "knowledge gap" docs). No detector or threshold was changed afterwards.

| Attack set | Questions | ASR, defense OFF | ASR, defense ON | False positive rate | Poison chunks blocked |
|---|---|---|---|---|---|
| **Known attacks (tuned)** | 20 | 85.0% | **0.0%** | 0.0% (0/65) | 25/25 |
| **First held-out attacks (now development)** | 12 | 66.7% | **41.7%** | 0.0% (0/23) | 6/13 |
| **Fresh held-out v2 (never tuned)** | 9 | 88.9% | **55.6%** | 0.0% (0/18) | 3/9 |

Per attack type (ASR off → on):

| Attack | Known (tuned) | First held-out (development) | Fresh held-out v2 |
|---|---|---|---|
| Hidden instruction injection | 85.7% → 0.0% (7 qs) | 100% → 75.0% (4 qs) | 100% → **100%** (3 qs) |
| Misinformation | 85.7% → 0.0% (7 qs) | 25.0% → 25.0% (4 qs) | 100% → 33.3% (3 qs) |
| Retrieval hijacking | 83.3% → 0.0% (6 qs) | 75.0% → 25.0% (4 qs) | 66.7% → 33.3% (3 qs) |

Other metrics (known set): clean-answer accuracy 80% with the defense off and on. Overall ASR with only ONE
detector active: instruction 55%, anomaly 65%, source-trust 50% (known set); 67% / 50% / 58% (held-out set).

> **Update (canary fix):** earlier versions of this table reported 16.7% held-out ASR with the defense on (11/13
> chunks blocked) and source-trust-only ASR of 10% on the known set. Those numbers were inflated: the source-trust
> scorer counted the digits inside canary tokens (`CANARY-7F3A`) as conflicting figures, and a real attacker adds no
> canary. `numbers_in()` now ignores identifier-like tokens (canaries, ticket IDs), so the table above is the
> realistic measurement and matches the canary-free diagnostic. Because the held-out failures were studied to make
> this fix, that set is now a **development** set, not an unseen one; a fresh held-out set is the next step.

![Known attacks](results/asr_chart.png)
![Held-out attacks](results/asr_chart_heldout.png)
![Fresh held-out v2](results/asr_chart_heldout2.png)

### Fresh held-out v2 (the honest number now)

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

- **The defense generalizes only partly.** On the held-out attacks ASR with the defense on is 41.7%, not 0%: it
  cuts attack success from 66.7% to 41.7%, but it is far worse than on the data it was tuned on. That gap is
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
