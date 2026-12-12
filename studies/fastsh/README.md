# Study 01 · The Cost of a Shorter Tool Response

[Paper](paper/main.pdf) · [LaTeX](paper/main.tex) · [Data dictionary](data/README.md) · [Estimates](results/estimates.json) · [Upstream feedback](issue.md)

## What can be reproduced?

Download [the standalone sensitivity calculator](results/calculator.html) and open it locally to vary the cap, token density, reuse, extra generation, and setup attribution. It contains only numeric data and runs without a server. Regenerate it with `python scripts/calculator.py`.

| Task | Command from this directory | Requirement |
| --- | --- | --- |
| Recompute estimates and paired resampling | `python scripts/analyze.py` | Python 3.11+, standard library |
| Rebuild vector figures | `python scripts/figures.py` | PyMuPDF 1.27.2.2 |
| Compile the report | `tectonic paper/main.tex` | Tectonic 0.17.0, TeX bundle |
| Rerun the public MCP fixture | `python scripts/replay.py OLD.exe NEW.exe` | Windows x86-64, tiktoken 0.12.0 and two verified binaries |
| Reconstruct a private trace | `python scripts/extract.py CODEX_DATA_DIRECTORY --exclude RESEARCH_THREAD_PREFIX` | Original private environment, not needed for the analysis |

For the optional steps, install the pinned Python packages in an isolated environment. Both Tectonic and tiktoken may fetch resources on first use. No model calls are required. Obtain the [1.4.2](https://github.com/QwinkleTee/fastsh/releases/tag/v1.4.2) and [1.4.3](https://github.com/QwinkleTee/fastsh/releases/tag/v1.4.3) Windows binaries from the upstream project and verify them against the published checksums. Do not install them globally: the replay launches each directly with the MCP argument.

By default the replay writes a fresh `build/replay.csv`, leaving the published data unchanged. Use `--out` to choose another destination. The private manifest is deliberately excluded. The synthetic experiment tests the same comparison procedure, not the same workload. Token totals can change with temporary path length and library versions. The analysis script expects the frozen release tables and checks their dimensions.

## Interpretation

The accounting model compares native execution with historical fastsh use. The version replay instead compares two fastsh binaries. The second does not identify the first. The estimates are API-price equivalents at the stated rates, not a bill or a forecast for a different user. The historical classification uses turn metadata, not the thread's latest model label.

The historical work preceded the paper. Early calculations used a shorter snapshot and a single assumed native cap. This release freezes the expanded sample and reports both the empirical cap proxy and fixed-cap alternatives. Neither is a randomized control. The prospective study in Appendix B has **not** been run.

## Data stewardship

The numeric records are frozen for audit. Do not commit fresh transcripts, private manifests, raw responses, or copies of upstream executables. Only the supplied CSV fields are intended for release. If reporting a replication, include the command mix, host boundary, model tariff, cache policy, software versions and task acceptance criteria. Report results for all attempts, including timeouts.

## Scope

The public analysis does not estimate the causal effect of fastsh on task completion, generalize from one operator to all users, or attribute a host delay to a specific component. All claims are open to correction.
