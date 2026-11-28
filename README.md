# Home Credit · Vercel Preview

This branch is a standalone Flask deployment. In Vercel, select this branch and leave Root Directory at the repository root.

The Overview and Segments pages read precomputed CSV metrics from the 184,506 labeled training cases. This Preview supports segment selection and group filtering. Research record drill-through and arbitrary range filters are available in the full local app. The prediction workspace uses 200 starting cases and 300 reserve cases.

## MySQL setup

Provision an empty MySQL database reachable from Vercel. Use the local export directory containing `demo_seed.sql.gz` and `manifest.json`. The SQL archive is provisioned separately from the web build.

With the deployment's Python dependencies installed, set `MYSQL_HOST`, optionally `MYSQL_PORT` (defaults to 3306), `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD` and strong values for `HC_ADMIN_PASSWORD`, `HC_MANAGER_PASSWORD`, and `HC_DASHBOARD_PASSWORD`. Run this once against the empty database:

```sh
python scripts/load_vercel_demo.py /path/to/vercel_demo
```

On Vercel, set the same MySQL connection variables and a strong random `FLASK_SECRET_KEY`. The account credentials are set during the database load. Sign in as `risk_manager`, download the template from the applications page, upload one of its reserve IDs, then open and score the new case.
