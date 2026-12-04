## Live comparison: Nash broker vs weighted vote

3 briefs, each through the generate loop with both rules. Steering panel: nash_agent, security_reviewer, simplifier, staff_engineer, product_lead. Blind panel: technical_writer, clarity_editor, reliability_engineer, maintainer. Up to 3 rounds, threshold 4, revision budget 8, spending limit $8 per generate run and $3 per blind review. Comparison id `5c5d4d68d1a9`.

| Rule | Briefs finished | Mean rounds | Mean steering score | Mean blind score | Total cost |
|---|---|---|---|---|---|
| nash_broker | 2 of 3 | 2.5 | 3.401 | 3.291 | $13.37 |
| weighted_vote | 2 of 3 | 2.5 | 3.562 | 3.376 | $11.45 |

### Each brief

| Brief | Rule | Rounds | Score by round (fixes applied) | Stopped because | Blind score | Blind decision | Cost | Runs |
|---|---|---|---|---|---|---|---|---|
| audit-log-export-prd | nash_broker | 2 | 3.224 (3), 3.216 (4) | no further improvement | 3.296 | revise | $4.99 | `9c97377ed1aa`, blind `01a5bd282a19` |
| audit-log-export-prd | weighted_vote | 3 | 3.421 (4), 3.55 (4), 3.548 (4) | no further improvement | 3.376 | revise | $6.52 | `ad86b9637159`, blind `99328c67dc58` |
| credential-leak-runbook | nash_broker | 3 | 3.14 (4), 3.577 (4), 3.477 (4) | no further improvement | 3.286 | revise | $8.39 | `ee7e21603722`, blind `4e69f1f8fff2` |
| credential-leak-runbook | weighted_vote | 2 | 3.293 (4), 3.575 (4) | stopped early: BackendError: Claude Code returned an error result: You've hit your 5-hour limit · resets 11:50pm (America/New_York) (exit code: 1) | — | — | $4.93 | `75a5425d5234`, blind `5ab432b46c63` |
| rate-limiter-design | nash_broker | 0 | — | BackendError: Claude Code returned an error result: You've hit your 5-hour limit · resets 11:50pm (America/New_York) (exit code: 1) | — | — | $0.00 | `f2e2cb6676b6` |
| rate-limiter-design | weighted_vote | 0 | — | BackendError: Claude Code returned an error result: You've hit your 5-hour limit · resets 11:50pm (America/New_York) (exit code: 1) | — | — | $0.00 | `2b6678985b17` |

The score by round is the steering panel's consensus after each draft, with the number of fixes the rule sent to the next draft. The blind score comes from a panel that shares no member with the steering panel and read only the brief and the final draft. `jjv render RUN_ID` shows any run. A handful of briefs is a reading, not a verdict: two runs of the same arm differ too.
