# Crunch Week Checker

See which weeks of the semester have too much work due, before they arrive.

## The problem

Each module announces its deadlines separately, so it's easy to miss that several big pieces of work land in the same week.

## How it works

1. Upload a CSV of your deadlines (task, module, due date, estimated hours), or use the sample semester.
2. The app adds up the hours due in each week (weeks start on Monday) and shows them as a bar chart.
3. Any week over your limit (15 hours by default, adjustable with a slider) is flagged as a crunch week, with its tasks listed biggest first.

## Tech stack

Python, Streamlit, and the `csv` and `datetime` standard libraries.

## Run it

```
pip install -r requirements.txt
streamlit run app.py
```
