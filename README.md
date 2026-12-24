# Zippto Night Owl: Are late-night orders making money?

## Key findings (since the 28 Sep 2026 launch)
- Night contribution margin per order: -Rs 21.52 (day: +Rs 97.17)
- Free delivery: +14.9% night orders per user, but lower margin per user
- The weekly lift faded to about 0% by week 8
- Only 1 of 16 night stores is slightly profitable

## Structure
- `src/` Python cleaning and analysis
- `sql/` SQL Server queries for the 12 questions
- `dashboard/` Streamlit app
- `reports/` result tables

## How to run
1. Put the dataset files in `data/raw/`
2. `python src/clean_data.py`
3. `python src/prepare_dashboard.py`
4. `python -m streamlit run dashboard/app.py`