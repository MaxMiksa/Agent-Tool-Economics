Thanks for building fastsh. I’ve been using it with Codex on Windows, and I wanted to share a few observations from my own setup.

I started [Agent Tool Economics](https://github.com/MaxMiksa/Agent-Tool-Economics) because I wanted to understand how the tools I use affect the time and money I spend on everyday coding tasks. With fastsh, I was curious how much of the benefit of shorter command output carries over to a full session, where Codex can reuse cached context or read a file again.

Here’s what I found:

- **Token use:** I replayed 63 read-only batches from my history with the same byte limits. In ordinary mode, 1.4.3 returned 11.1% more estimated tokens than 1.4.2, but also showed 13.5% more numbered lines. Most batches were file reads.
- **Cost:** Across 129 sessions, my model estimated that fastsh saved about USD 4.56 compared with a simulated native shell workflow. Different assumptions about missing output ranged from USD 3.51 in extra cost to USD 13.68 in savings, so I couldn’t tell whether I actually saved money.
- **Time:** In 14 paired searches, median wait time was 478 ms with fastsh and 776 ms with the native runner. One slow fastsh call left just 120 ms of savings across all 14 pairs. I didn’t measure whole-task completion time.

I wrote up the details with help from Codex. I’m sharing them here simply as a reference from one user’s workflow.

[Report (PDF)](https://github.com/MaxMiksa/Agent-Tool-Economics/blob/main/studies/fastsh/paper/main.pdf) · [Anonymized data](https://github.com/MaxMiksa/Agent-Tool-Economics/tree/main/studies/fastsh/data) · [Analysis and replay scripts](https://github.com/MaxMiksa/Agent-Tool-Economics/tree/main/studies/fastsh/scripts)
