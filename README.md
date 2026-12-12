# Agent Tool Economics

**Does a tool lower the cost of an accepted result, or just shorten a response?**

> Rather than proving a mathematical theorem, this report documents how Max Kong models and analyzes data from his own use of AI tools to assess whether agent tools save time and money.

This project studies tools used by AI agents. It separates observed usage, replay measurements, and model-dependent estimates. The distinction matters when faster commands do not shorten the critical path or a shorter response causes an extra turn.

## Study 01 · fastsh on Windows

[Read the working paper (PDF)](studies/fastsh/paper/main.pdf) · [Study workspace](studies/fastsh/) · [Numerical results](studies/fastsh/results/estimates.json) · [Methods](studies/fastsh/data/README.md)

| Evidence | What we found |
| --- | --- |
| 129 Codex sessions | 732.05 million classified tokens, of which 721.45 million were cached input. This is repeated context, not 732 million newly written tokens. |
| Native counterfactual | The central estimate favors fastsh by $4.56. Plausible missing-text assumptions move it from a $3.51 loss to a $13.68 saving. **The sign is not established.** |
| 63 paired batches | At the same byte budgets, 1.4.3 returned 11.1% more tokens and 13.5% more numbered lines than 1.4.2. A line count is not a correctness measure. |
| 14 host comparisons | Median latency favored fastsh; aggregate savings were 120 ms. The comparison did not measure completed tasks. |

## Reproduce the accounting

From the repository root, with Python 3.11 or later:

~~~sh
python studies/fastsh/scripts/analyze.py
~~~

The analysis runs offline without model access, private transcripts, third-party dependencies, or a fastsh installation. Additional options for rebuilding the paper and replaying the synthetic fixture are in the [study guide](studies/fastsh/README.md).

## Research policy

- Publish the unit of analysis, inclusion rules, numerical observations, and uncertainty alongside each claim.
- Keep measured outcomes separate from simulated alternatives. Preserve unfavorable outcomes and long waits.
- Do not publish prompts, private working trees, user paths, account records, or raw logs.
- State which parts can be independently rerun and which can only be checked arithmetically.
- Do not equate output size with task success. Report the cost of unsuccessful attempts.

Independent, exploratory work by MaxMiksa with AI assistance. No affiliation with the tools evaluated is implied.
