# Waste Collection Analytics

A Streamlit dashboard for monitoring waste collection pickups, route performance, waste analysis, and project reports.

## Features
- Dashboard with pickup and collection KPIs
- Route analytics and efficiency charts
- Pickup search, status filtering, and CSV export
- Waste distribution and planned-versus-collected analysis
- Downloadable reports and SQLite database connectivity check

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Project structure

```text
Waste_Collection_Analytics/
├── app.py
├── requirements.txt
├── README.md
├── data/
│   ├── integrated_data.csv
│   ├── pickup_logs.csv
│   ├── routes.csv
│   └── schedules.csv
├── database/
│   └── waste_management.db
└── reports/
    ├── exceptions.csv
    └── route_performance.csv
```

The application uses paths relative to `app.py`, so it does not depend on Google Colab or a mounted Google Drive.
