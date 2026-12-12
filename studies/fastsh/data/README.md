# Measurement dictionary

All tables are UTF-8 CSV. The trace window is 2026-12-12 00:00 inclusive through 2026-12-13 04:59 exclusive, UTC+08:00. The research conversation itself was excluded.

| File | Unit | Fields |
| --- | --- | --- |
| usage.csv | Calendar day | day of December; deduplicated events; fresh input, cached input, generated tokens and unclassified residual |
| batches.csv | Batch-bearing tool response, sorted by numeric values | visible body tokens; lean body tokens; original bytes reported for capped output (0 otherwise); job count; cleaned saved length in tokens (−1 unavailable); modeled subsequent prefix reads |
| limits.csv | Native budget proxy | token cap and number of snippets assigned to that cap, including a 10,000 default |
| overhead.csv | Whole window | estimated setup and tool-discovery charges in fresh, cached and generated tokens |
| native.csv | Matched caller measurements | seven numeric case labels, NF = native then fastsh, FN = reverse; milliseconds at the caller and within each runner |
| paired.csv | One MCP return, private-workload replay | case, compact mode, repetition, old version first, version (0 = 1.4.2, 1 = 1.4.3), round trip in nanoseconds, normalized tokens, line-number matches, cap flag, failure flag |
| synthetic.csv | One MCP return, public synthetic fixture | same schema as paired.csv; identifiers are local to this fixture |

The binary fields use 1 for true. The internal native time in native.csv was rounded to milliseconds. The original caller values were recorded at millisecond resolution. For version replay, response normalization replaces elapsed-time markers and variable overflow file names. A numbered line matches a line beginning with digits and a colon; it is not necessarily unique or useful. The failed flag detects a batch failure marker or a tool error. The paired clock includes the pipe round trip, not the outer Codex transport or decoding.

## Reconstruction

The extractor reads local rollout files without sending them anywhere. It limits overflow recovery to matching files in the temporary directory. Running it later is not expected to reproduce expired files. The generated aggregate is stored in an ignored directory by default. No command text from transcripts is executed by the extractor.

The matched sample is selected by survival and size agreement. Earlier density calibration used 198 matching returns from a shorter snapshot; the three quartiles and the per-job byte correction are frozen constants in the model. Recovery for the larger snapshot yielded 214 matches. The initial calibration records are not a held-out validation set. The 1,172 unmatched capped responses are modeled, not quietly discarded.

In estimates.json, fixed_cap key 0 means identical selected content with leaner framing, not unlimited output. Both replay sections use mode keys 0 (ordinary) and 1 (compact). Inside each mode the two version arrays contain, in order, mean pass tokens, mean pass numbered lines, mean capped count, mean flagged count, median ms, mean ms and nearest-rank p95 ms. Intervals are relative percentage changes resampled at case level. Token directions count increases, ties and decreases. The synthetic grid repeats some query shapes; do not interpret its intervals as population uncertainty.
