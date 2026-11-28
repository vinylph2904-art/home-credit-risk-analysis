# Home Credit · Vercel Preview

This branch is a standalone Flask demo. Select `vercel-preview` in Vercel, leave the Root Directory at the repository root, and set `VERCEL_SUPPORT_LARGE_FUNCTIONS=1` for Preview. Fluid Compute must be enabled. The demo opens directly and requires no MySQL connection or login configuration.

- **Tổng quan and Phân khúc** use the original dashboard templates with CSV metrics and precomputed charts from 184,506 labeled training cases.
- **Demo dự đoán** opens with 200 cases. Download a CSV template, import IDs from the 300 reserve cases, and score a case with the existing CatBoost model.
- **Đánh giá mô hình** displays the saved validation results.
- Imported IDs and scores persist in browser storage for the current site URL. The full local app provides role-based login, research record drill-through, and shared scoring history.

To run the demo locally with the requirements installed:

```sh
python -m flask --app app run
```
