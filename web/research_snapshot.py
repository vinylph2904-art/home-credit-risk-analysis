"""Read precomputed research aggregates for the Vercel demo."""
from functools import lru_cache
import os

from flask import render_template, request, url_for
import pandas as pd

from web import runtime
from web.financial import DIMENSIONS, bar_figure


def enabled():
    return os.environ.get('HC_RESEARCH_SNAPSHOT') == '1'


@lru_cache(maxsize=1)
def read_summary():
    return pd.read_csv(runtime.ROOT / 'deploy_data/research_summary.csv')


def render(overview):
    dimension = request.args.get('segment', 'credit_band')
    if dimension not in DIMENSIONS:
        raise ValueError('Chiều phân tích không hợp lệ.')
    report = read_summary()
    groups = runtime.records(report.loc[report['dimension'] == dimension])
    selected = request.args.get('finance_group')
    summary = runtime.records(report.loc[report['dimension'] == 'overall'])[0]
    if selected:
        match = next((row for row in groups if row['label'] == selected), None)
        if match is None:
            raise ValueError('Nhóm phân tích không hợp lệ.')
        summary = match
    links = {row['label']: url_for(request.endpoint, segment=dimension, finance_group=row['label'])
             for row in groups}
    return render_template('research_snapshot.html',
        active='dashboard' if overview else 'risk_dashboard', overview=overview,
        plotly_enabled=True, dimensions=DIMENSIONS, dimension=dimension, selected=selected,
        groups=groups, summary=summary,
        rate_chart=bar_figure(groups, 'rate', 'snapshot-rate', 'Tỷ lệ khó khăn thanh toán', percent=True, links=links))
