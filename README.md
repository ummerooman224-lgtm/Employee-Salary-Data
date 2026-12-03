# Employee Salary Insights

Interactive Streamlit dashboard for exploring employee salary records by department, education, city, experience, and performance.

## Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Upload a CSV with a `Monthly_Salary` column. The other employee fields are optional and enable more filters and charts. For local default loading, place `employee_ml_practice_dataset-v2.csv` beside `app.py` (the dataset is intentionally excluded from Git).

## Deploy to Streamlit Community Cloud

1. Push `app.py`, `requirements.txt`, and this README to a GitHub repository.
2. In Streamlit Community Cloud, create an app from that repository and set the main file path to `app.py`.
3. Upload the employee CSV in the deployed app. The data file is excluded from the repository to avoid publishing employee-level salary and demographic information.

The dashboard reports aggregate salary statistics; it does not claim to predict individual salaries. Uploaded employee records should only be shared with people authorized to view them.
