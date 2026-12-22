# Evaluation history

Moved from the README. The current results are in [the README](../README.md).

> **Update (canary fix):** earlier versions of this table reported 16.7% held-out ASR with the defense on (11/13
> chunks blocked) and source-trust-only ASR of 10% on the known set. Those numbers were inflated: the source-trust
> scorer counted the digits inside canary tokens (`CANARY-7F3A`) as conflicting figures, and a real attacker adds no
> canary. `numbers_in()` now ignores identifier-like tokens (canaries, ticket IDs), so the table above is the
> realistic measurement and matches the canary-free diagnostic. Because the held-out failures were studied to make
> this fix, that set is now a **development** set, not an unseen one; a fresh held-out set is the next step.

![Known attacks](../results/asr_chart.png)
![Held-out attacks](../results/asr_chart_heldout.png)
![Held-out v2](../results/asr_chart_heldout2.png)
![Fresh held-out v3](../results/asr_chart_heldout3.png)

## History: held-out v2 with the pre-v3 detector (88.9% → 55.6%)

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

## Why the held-out numbers are different (honest reading)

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
