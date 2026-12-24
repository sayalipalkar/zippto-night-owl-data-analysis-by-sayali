# AI judgment

**Where AI helped.** Claude (Anthropic) did the first pass of this project: profiling the raw files, writing the cleaning and question SQL, the experiment and forecast scripts, the dashboard and the drafts of the report and memo.

**How it was checked.**
- The headline answers (Q1-Q6, Q8, Q9) were recomputed in separate pandas code from the raw CSV and matched the SQL.
- The dashboard code was executed with a stand-in for Streamlit; its night filter reproduced Q6 (-21.52) and Q8 (85.7%).
- Cleaning assumptions were tested: duplicate copies agree on time and amounts after IST conversion; every refund matches a delivered order.

**Where a first attempt was wrong or weak.**
- A full-row duplicate check, the obvious first try, finds 1,133 duplicates. The true figure is 3,702, because copies differ in timezone format and city spelling.
- The forecast model looked reasonable but its backtest (7.8% error) is slightly worse than repeating last week (7.6%). It is reported as such.

**My own checks** (author to complete before submitting):
- [ ] What I re-ran or verified myself:
- [ ] One thing I disagreed with or changed:
