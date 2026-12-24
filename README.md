# Zippto Night Owl: do late-night orders make money?

**No.** Night margin is INR -21.52 per order; day is +97.17.

- Report: [docs/report.pdf](docs/report.pdf)
- CFO memo: [docs/cfo_memo.pdf](docs/cfo_memo.pdf)
- Answer table with queries: [results/answers.md](results/answers.md)
- AI judgment: [docs/ai_judgment.md](docs/ai_judgment.md)
- Live dashboard: https://zippto-night-owl-sayali.streamlit.app

## Run it
```bash
pip install -r requirements-analysis.txt
streamlit run app.py


python run_pipeline.py        # cleaning + 12 questions + unit economics
python analysis/experiment.py
python analysis/scenarios.py
python analysis/bonus.py
```

## Files
| Path | What it does |
| --- | --- |
| `sql/01_clean.sql` | Timezones, cities, duplicates, refunds, test orders, margin |
| `sql/02_questions.sql` | The 12 questions |
| `sql/03_unit_economics.sql` | Margin by hour band, city, group, week |
| `analysis/` | Experiment, scenarios, bonus |
| `app.py` | Dashboard |
