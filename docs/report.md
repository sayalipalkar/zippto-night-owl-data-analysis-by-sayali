# Zippto Night Owl: are late-night orders making or losing money?

**Answer: losing.** Since launch, a night order earns INR -21.52 of contribution margin; a day order earns +97.17. Free delivery raises night order frequency for a few weeks, then the effect disappears.

## 1. Data quality (M1)

| Issue | Rows affected | Fix |
| --- | --- | --- |
| Timestamps: `legacy_pos` is UTC, `app` is IST | 102,224 | Add 5h30m to UTC rows |
| City spellings (13 variants) | 102,359 non-standard | Trim, lower-case, map to 4 names |
| Duplicate rows | 3,702 (3,477 delivered, 123 refunds, 102 cancelled) | One row per (order_id, status) |
| Test orders (`is_test`, customer C_TEST_QA) | 900 after de-dup (917 raw) | Excluded |
| Refunds as negative rows, id ends `-R` | 10,005 | Netted onto the original order, at its time |
| Cancelled orders | 8,661 | Excluded |

Counts: 340,249 raw rows, 336,547 after de-duplication, **316,981 clean delivered orders**.

Why the duplicate key is (order_id, status): the two copies of an order can differ in timezone format and city spelling, so a full-row comparison finds only 1,133 of them. After conversion to IST the copies agree on time, amounts and customer.

Why timezone matters: without converting UTC, night orders would be counted as 27,289 instead of 29,343.

## 2. Unit economics (M2)
Margin = 22% x (GMV - discount) + delivery fee - rider cost by IST hour - 7 packaging - night store cost. Store cost is INR 2,300 x 16 night stores x 56 nights = INR 20.6 lakh, shared over night orders (per city and week). There were no empty store-nights (896 of 896 had orders). Refunds are not deducted in the headline, following the cost sheet's definition of net revenue.

Per order, since launch (INR):

| Hour band | Orders | GMV | Net revenue | Rider | Packaging | Store | Margin |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 00-04 night | 29,343 | 475 | 113.7 | 58 | 7 | 70.2 | -21.5 |
| 06-10 | 14,529 | 574 | 138.7 | 34 | 7 | 0 | 97.7 |
| 10-14 | 31,949 | 577 | 139.4 | 34 | 7 | 0 | 98.4 |
| 14-18 | 33,701 | 576 | 139.1 | 34 | 7 | 0 | 98.1 |
| 18-22 | 49,548 | 574 | 138.8 | 34 | 7 | 0 | 97.8 |
| 22-24 | 14,656 | 575 | 139.0 | 42 | 7 | 0 | 90.0 |

Margin per order by city:

| Hour band | Bengaluru | Mumbai | Gurugram | Hyderabad |
| --- | --- | --- | --- | --- |
| 00-04 night | -1.8 | -9.4 | -50.7 | -52.1 |
| Day (all bands) | 97.0 | 97.1 | 97.6 | 97.1 |

Before store cost a night order earns +48.71, so the loss is a density problem as much as a fee problem. With refunds deducted: night -34.44, day +86.76.

## 3. The 12 questions (M3)
Queries and full output are in `results/answers.md` and `sql/02_questions.sql`.

| # | Question | Answer |
| --- | --- | --- |
| 1 | Delivered orders, 16 weeks | 316,981 |
| 2 | Net GMV since launch, INR | 1. Bengaluru 32,123,772; 2. Mumbai 29,164,027; 3. Gurugram 17,017,373; 4. Hyderabad 16,815,853 |
| 3 | Night share of orders | 16.89% |
| 4 | AOV night / day, INR | 475.08 / 575.30 |
| 5 | On-time night / day | 80.31% / 66.58% |
| 6 | Margin per order night / day, INR | -21.52 / 97.17 |
| 7 | Most negative city at night | Hyderabad (-52.14) |
| 8 | Night repeat rate | 85.72% |
| 9 | Refund rate night / day | 2.72% / 1.81% |
| 10 | Duplicate rows removed | 3,702 |
| 11 | Raw UTC rows | 102,224 |
| 12 | Night orders per user: free / control, lift | 0.7467 / 0.6501, +14.85% |

## 4. Experiment: free night delivery (M4)
Unit: assigned customer, intention to treat, 28 Sep to 22 Nov. Difference in means with 95% CI (Welch, normal approximation); ratio metrics use the delta method because orders cluster within users.

**Randomisation.** 21,098 free vs 20,902 control (p=0.34). Pre-launch orders, GMV, margin, refunds and city mix are balanced (all p>0.1). One exception: signup date differs by about 3 days (p=0.009). Past behaviour is balanced, and CUPED adjustment on pre-period orders leaves the result unchanged. Night fee paid: control 25, free group 0.

| Metric (per user unless stated) | Control | Free | Difference [95% CI] | p |
| --- | --- | --- | --- | --- |
| Night conversion | 21.18% | 21.53% | +0.35 pt [-0.43, +1.14] | 0.38 |
| Night orders | 0.650 | 0.747 | +0.097 [0.067, 0.126] | <0.001 |
| Day orders | 3.421 | 3.454 | +0.033 [-0.026, 0.091] | 0.28 |
| All orders | 4.071 | 4.201 | +0.129 [0.064, 0.195] | <0.001 |
| Night AOV, INR | 474.5 | 475.5 | +1.0 [-4.2, 6.2] | 0.71 |
| Night margin per order before store, INR | 61.99 | 37.26 | -24.73 [-25.87, -23.59] | <0.001 |
| Margin per user, all hours, before store, INR | 371.84 | 364.37 | -7.47 [-13.77, -1.16] | 0.02 |

**Novelty effect.** Weekly lift in night orders: 36.6, 27.2, 12.0, 14.4, 10.2, 12.5, 7.5, 0.0%. Lift was 22.4% in weeks 9-12 and 7.5% in weeks 13-16; the fall is significant (p<0.001). The 8-week average of 14.85% overstates the lasting effect.

**Could this be wrong?** Riders and stores are shared by both groups, so groups can affect each other. Week 16 has a wide interval (-7% to +7%), so a small lasting lift is still possible. Eight weeks cannot show long-run habit.

## 5. Dashboard (M5)
`app.py` (Streamlit): orders, GMV, AOV, margin per order, repeat rate, on-time %; filters for city, hour band, week and experiment group; drill-down city, store, order. Store cost is allocated by city-week, so store-level margin is an allocation and not that store's actual cost.

---
## 6. CFO memo (M6)
**To:** CFO  |  **Data:** 8 weeks since launch (28 Sep to 22 Nov 2026), cleaned delivered orders

**Decision**
**Do not keep night delivery as it runs today.** (1) End the free night delivery now and charge INR 25. (2) Stop night service in Gurugram and Hyderabad. (3) Keep Bengaluru and Mumbai for 8 more weeks only, and close them too unless margin after refunds reaches zero.

**Evidence**
**1. Nights lose money.** Margin per order is INR -21.52 at night against +97.17 by day, a loss of INR 6.3 lakh in 8 weeks. All four cities are negative: Bengaluru -1.8, Mumbai -9.4, Gurugram -50.7, Hyderabad -52.1. Rider cost (58 vs about 34-42) and store cost (70 per order) cause it.

**2. Free delivery buys little and fades.** It raised night orders per user by 14.9% (95% CI about 10% to 19%), but the weekly lift fell from 37% in week 1 to 0% in week 8. It did not bring measurably more users to night ordering (+0.35 points, p=0.38). Margin per night order fell from -8.38 to -32.86.

**3. No habit spillover is visible.** Free delivery did not measurably raise daytime orders (+0.03 per user, p=0.28). Night adopters' day ordering did not rise against other users.

**Weekly night profit/loss, INR (run-rate of weeks 5-8)**

| Option | Before refunds | After refunds |
| --- | --- | --- |
| Today | -81,600 | -127,400 |
| Fee charged, all 4 cities | -43,200 | -89,300 |
| Fee charged, Bengaluru + Mumbai only | +10,400 | -19,900 |
| Close all nights | 0 | 0 |

The recommended option improves the run-rate by about INR 92,000 a week (before refunds).

**Risks**
- **Refunds decide the last step.** Night refund rate is 2.72% of GMV (day 1.81%). Counting refunds, even Bengaluru and Mumbai lose money, so closing everything is better unless refunds fall or density rises to about 47 orders per store-night (now 43 and 37).
- **Withdrawing a free perk may hurt more** than never offering it. The control group never had it. Watch order drop in former free-delivery users.
- **Untested:** city closure, and whether store cost is fully avoidable. Consolidating to fewer night stores could be tested instead of closing.
- **Short history:** 8 weeks, one season. Habits may take longer to form.

**Gate at week 8 (Bengaluru, Mumbai):** continue only if margin after refunds is zero or better.

---
## 7. Bonus
**Do night users order more by day?** No evidence. Day orders per night adopter went from 3.45 to 3.44; other users 3.40 to 3.44. Difference-in-differences -0.05 [-0.11, +0.01]. Adopters chose themselves, so this is descriptive; the randomised comparison above agrees.

**4-week night forecast.** Level of the last 28 days x weekday pattern, per city: about 3,570 orders a week (Bengaluru 1,211, Mumbai 1,104, Gurugram 642, Hyderabad 613). Backtest on the last 14 days: city-day error (WAPE) 7.8%, against 7.6% for simply repeating last week, so the model is no better than that baseline. It assumes today's fee policy and does not apply if the recommendation is adopted.

## 8. AI judgment (M7)
See `docs/ai_judgment.md`.
