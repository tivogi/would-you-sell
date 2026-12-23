# Five mistakes

The three false alarms the model was most sure of, and the two largest pumps it missed, all on the newest dates. The dot marks where the case opened. Each panel shows seven minutes and has its own scale.

![Price around five mistakes](img/errors.svg)

| Case | What happened | Likely cause |
|---|---|---|
| OG, 2021-02-21 21:00:10 | Up 15% thirteen seconds after the hour, and all of it gone within a minute | Probably a pump that is on neither list. It has the timing and the shape |
| OG, 2022-02-13 20:09:38 | Climbed 24% in two and a half minutes and lost most of it in the next minute and a half | It has the shape of a pump, but not the timing. The lists cannot settle it |
| LIT, 2021-07-26 07:44:35 | Rose 15% and was still there five minutes later | A real rise with sudden demand. In its first seconds it looks the same |
| NAS, 2021-11-14 14:58:23 | A small move opened the case. The real climb, 57%, came a minute and a half later | The measurement, not the model: only the first minute of the first case counts |
| GTO, 2020-11-03 15:59:59 | Rose 17% in steps | One unit in the last decimal was already 2.7% of the price, so the everyday noise of this coin is large too |

## Are the false alarms false?

At the strict threshold 13 ordinary rises set it off, which the report counts as 12 because two rang together. Of those rises, 46% open within two minutes of a round hour or half hour. Among all ordinary rises it is 15%, close to the 13% expected by chance. Groups announce at round times, so some of those alarms are probably pumps nobody listed. The [month of the whole market](EVALUATION.md#a-whole-month-of-the-whole-market) shows the same. They still count as errors in every number of the report.

## What would help next

1. Keep watching while a move is alive, instead of one fixed minute. It needs a fresh test period, because this one has been seen.
2. Measure the rise in price steps as well as in percent, for coins whose smallest step is large.
3. Review the alarms near round hours by hand, against archived messages.
