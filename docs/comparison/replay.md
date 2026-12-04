## Broker evaluation (replay on recorded live panels)

12 saved runs from `~/.jjv/runs`, seed 7. The final verdicts of each run, as real Judges wrote them, with each run's own revision budget. Reproduce with `python -m jjv.eval_broker --records ~/.jjv/runs --seed 7`.

| Metric | Better | Nash broker | Weighted vote |
|---|---|---|---|
| Loud-judge displacement | lower | 0.283 | 0.456 |
| Noise stability | higher | 0.742 | 0.792 |
| Veto satisfaction | higher | 1.0 | 1.0 |
| Judges shut out (avg) | lower | 0.333 | 0.5 |
| Utilitarian efficiency | higher | 0.993 | 1.0 |

The two rules' fix lists overlapped by 73% on average (mean Jaccard 0.733).
Reputation is not applied in the replay, and a loud Judge is simulated by inflating one real Judge's severities, so this tests the rules on real findings, not how Judges would respond to each other under each rule.
