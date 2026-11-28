# Home Credit · Vercel Preview

The Preview uses the original Flask routes and templates for login, user management, profile review, credit history, and scoring. The research overview and segments load precomputed reports from `deploy_data`. CatBoost reads the 182 scoring features for 200 starter and 300 reserve profiles from `deploy_data/demo_profiles.csv`.

## Shared demo database

Use an empty MySQL 8 database reachable from Vercel. It stores demo accounts, assignments, and scoring history, plus the 500 source profiles and their history for the original profile and diagnostic views. The full research dataset stays outside the demo. Research drill-through and arbitrary research range filters are available in the full local app.

On the machine containing the export, first set `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD` and strong passwords for `HC_ADMIN_PASSWORD`, `HC_MANAGER_PASSWORD`, and `HC_DASHBOARD_PASSWORD`. Then run:

```powershell
py -3.14 -X utf8 scripts/load_vercel_demo.py E:/UEL/home_credit/project/tmp/vercel_demo
```

The loader imports the export, creates the three accounts, and scores the 200 starter cases. The manager can import reserve IDs using the original CSV/Excel template and assign cases to the analyst. Assignments and scores are persisted across clients.

## Vercel

Use branch `vercel-preview` and leave Root Directory at the repository root. Enable Fluid Compute and set `VERCEL_SUPPORT_LARGE_FUNCTIONS=1` for Preview. Set the same five MySQL connection variables and a random, stable `FLASK_SECRET_KEY` for Preview. The three web account passwords are set during the database load. Open the new Preview deployment, then sign in as `admin`, `risk_manager`, or `analyst`.
