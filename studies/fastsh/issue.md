Thanks for building fastsh. Could we measure whether the new output framing helps an agent **avoid a second read**, alongside how many bytes it sends?

I compared 1.4.2 and 1.4.3 on Windows x86-64 using 63 read-only batches drawn from my Codex history. Each pair used the same files, commands and byte limits. I alternated which binary ran first, with four repetitions per mode and version (1,008 local MCP calls). The sample is slice-heavy: 59 of 63 batches began with `slice`.

| Ordinary mode, average per 63-case pass | 1.4.2 | 1.4.3 |
| --- | ---: | ---: |
| Estimated response tokens | 72,895.5 | 81,008 |
| Lines starting with a line number and colon | 4,448.5 | 5,047 |
| Capped responses | 43 | 43 |

**The newer version returned 11.1% more tokens but exposed 13.5% more numbered lines.** That could be a worthwhile trade. Neither count tells us whether the agent received the fact it needed. A public synthetic fixture produced a much smaller token difference (+1.6%), so I would not generalize the 11.1% figure.

I also examined 129 sessions on one installation. A fixed-behavior model gave a $4.56 saving against a simulated native alternative, but changing how missing text was estimated moved the result from a $3.51 loss to a $13.68 saving. Only 214 of 1,386 capped returns had recoverable text. **This is not a measured billing reduction or a controlled task-level comparison.** In a separate seven-query host test, median latency favored fastsh, but the total difference was just 120 ms over 14 pairs.

Would you be open to a small benchmark that puts a required line near a budget boundary and reports (1) whether that line survives, (2) how many follow-up reads it takes to recover it, and (3) total response tokens through recovery? This seems complementary to #109: the question here is how to evaluate framing policies, not how to assign priority to a job.

[Working paper](https://github.com/MaxMiksa/Agent-Tool-Economics/blob/main/studies/fastsh/paper/main.pdf) · [Numeric records and limitations](https://github.com/MaxMiksa/Agent-Tool-Economics/tree/main/studies/fastsh/data) · [Offline analysis and public replay](https://github.com/MaxMiksa/Agent-Tool-Economics/tree/main/studies/fastsh)

The original projects and conversation text are private. The numerical analysis runs without a model or account. I used Codex to help with the analysis and writing. Corrections to the baseline or the interpretation of the framing change would be especially welcome.
