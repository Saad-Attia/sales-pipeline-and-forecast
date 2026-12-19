# Findings: Cobalt Route sales pipeline and forecast (simulated data)

All numbers are produced by `python/03_analysis.py` from `data/clean/`. Bookings are after discount, in USD.

## 1. The team stopped hitting the number in 2025
- Quota attainment fell from **100.2%** in 2024 to **87.3%** in 2025: bookings grew 17% ($5.31M → $6.24M) while quota grew 35%.
- The 2025 plan assumed more pipeline would mean more bookings. Deals created rose **26%** (1,522 → 1,919) and deals won 36%, but the average won deal fell 14% ($27K → $23K), so bookings grew far less than quota.
- The reported 2025 win rate (15.5%) flatters the team: 128 deals with 2025 close dates were never closed out. Counting them as lost, it is **14.5%**.
- Q2 and Q3 2025 closed at 77.3% and 73.8% of quota. Reps at or above quota in a quarter: 45.5% in 2024, 42.6% in 2025.

## 2. Where deals stall
| Stage step | 2024 deals | 2025 deals |
|---|---|---|
| Prospecting → Discovery | 71.7% | 67.2% |
| Discovery → Demo | 65.9% | 62.1% |
| Demo → Proposal | 59.5% | 54.2% |
| Proposal → Negotiation | 72.4% | 73.8% |
| Negotiation → Closed Won | 69.4% | 83.2% |

- The biggest drop is **Demo → Proposal**: 59.5% → 54.2%. (2025 deals still open are not counted yet, so the later 2025 steps are an early read.)
- **Outbound** deals reach Proposal after a demo 43.1% of the time vs 64.4% for inbound, and win 8.3% vs 17.2%. Outbound went from 30% to 44% of new deals in 2025 (new SDR push), so the pipeline grew in the weakest source.
- **Mid-Market proposals take longer:** median days in Proposal 22.0 → 29.8 (procurement reviews).

## 3. Discounts do not buy wins
| Segment | Win rate at 0-10% | 10-20% | 20%+ |
|---|---|---|---|
| SMB | 81.0% (n=189) | 73.5% (n=170) | 57.1% (n=35) |
| Mid-Market | 85.0% (n=20) | 78.2% (n=78) | 63.0% (n=27) |
| Enterprise | 100.0% (n=2) | 68.8% (n=32) | 84.2% (n=19) |

- Win rate after reaching Negotiation, deals created 2024-2025. In SMB and Mid-Market, deals with 20%+ discount won **less** often; Enterprise samples are small.
- **End-of-quarter discounting:** deals closed in the last two weeks of a quarter carried an average discount of 18.5% vs 12.1% the rest of the quarter.
- In 2025, won deals gave away **$171K** of list price in discount above 15%.

## 4. The forecast is biased, and slipped deals inflate it
- Team week-1 commit vs actual bookings: +3.4%; by week 7: +2.6%.
- Over-committers: Daniel Okafor +39%, Grace Liu +28%, Sofia Marin +18%; under-committers: Lukas Weber -19%, Omar Haddad -19%, James Porter -16%, Clara Jensen -16%, Marco Rossi -13%.
- Win rate of deals that reached Proposal, by times the close date was pushed: 0 → **75.5%**, 1 → 47.6%, 2 or more → **15.6%**.

## 5. Q1 2026 pipeline looks healthy until you weight it honestly
- Open pipeline closing in Q1 2026: **$4.81M**, 2.4x the $2.02M quota.
- Weighted by CRM stage probability: $1.94M (96.0% of quota). Weighted by the **win rates 2025 deals actually achieved from each stage**: **$1.81M (89.5% of quota)**, a gap of $212K.
- $393K of the Q1 pipeline is in deals that have already slipped twice or more.
- A further **128 stale deals ($2.98M)** are still open with close dates in the past: 34% of all open pipeline value. They are excluded above.
- History says coverage matters: rep-quarters that started under 2x coverage averaged 66.1% attainment; 3x and above averaged 111.7%.

## What to do
1. **Add a qualification gate before Demo** for outbound deals (budget, timeline, decision maker confirmed) so AE time goes to deals that can reach Proposal.
2. **Close out stale deals** (128 deals, $2.98M) and make "close date in the past" an automatic task for the owner.
3. **Forecast rule:** deals that have slipped twice move out of Commit until the buyer confirms a date. Review the three over-committers' commits weekly.
4. **Discount approval above 15%** by the sales manager, with no extra end-of-quarter allowance: deeper discounts are not winning more deals ($171K given away above 15% in 2025).
5. **Plan Q1 2026 on expected bookings, not CRM stage probability:** close a $212K gap with more qualified pipeline now, mainly in SMB, Mid-Market.
