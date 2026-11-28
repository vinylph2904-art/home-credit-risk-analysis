# Home Credit · Vercel Preview

This demo uses the original Flask templates for login, profile review, credit history, model evaluation and administration. The research dashboard uses precomputed chart data and CSV summaries. All source profiles, credit history and CatBoost scoring inputs come from CSV files in `deploy_data`.

## Preview environment

Use the `vercel-preview` branch with the repository root as the Root Directory. Enable Fluid Compute and configure the following environment variables for **Preview**:

| Variable | Value |
| --- | --- |
| `VERCEL_SUPPORT_LARGE_FUNCTIONS` | `1` |
| `FLASK_SECRET_KEY` | A stable random signing secret |
| `HC_ADMIN_PASSWORD` | Demo password for `admin` |
| `HC_MANAGER_PASSWORD` | Demo password for `risk_manager` |
| `HC_DASHBOARD_PASSWORD` | Demo password for `analyst` |

Use separate passwords of at least 8 characters. Redeploy after saving the variables.

## Demo workflow

The manager sees 200 starter cases and can import from 300 reserve cases through the original CSV/Excel import. The analyst starts with 15 assigned cases. To demonstrate assignment, assign a case as the manager and then sign in as the analyst **in the same browser**.

Source CSVs are indexed in temporary in-memory SQLite. The signed browser session holds demo changes and has a size limit. Browsers and deployment URLs have independent changes. The three accounts are configured through Vercel. Account creation, role changes and password changes are restricted in this demo. Research range filters and record-level research drill-through require the full local dataset.

## Local run

Set the same secret and three passwords in your shell, install the Python dependencies, and run `python -m flask --app app run` from the branch root.
