"""Read precomputed research aggregates for the Vercel demo."""
import json
from functools import lru_cache
import os

from flask import render_template, request, url_for
import pandas as pd

from web import runtime
from web.financial import DIMENSIONS, RATIOS, bar_figure


def enabled():
    return os.environ.get('HC_RESEARCH_SNAPSHOT') == '1'


@lru_cache(maxsize=1)
def read_summary():
    return pd.read_csv(runtime.ROOT / 'deploy_data/research_summary.csv')


@lru_cache(maxsize=1)
def dashboard_layouts():
    source = runtime.ROOT / 'deploy_data/dashboard_layout.json'
    return json.loads(source.read_text(encoding='utf-8'))


@lru_cache(maxsize=1)
def ratio_panels():
    source = runtime.ROOT / 'deploy_data/research_ratio_panels.json'
    return json.loads(source.read_text(encoding='utf-8'))


def render(overview):
    dimension = request.args.get('segment', 'credit_band')
    if dimension not in DIMENSIONS:
        raise ValueError('Chiều phân tích không hợp lệ.')
    group = request.args.get('finance_group')
    layouts = dashboard_layouts()
    layout = layouts.get('overview' if overview else dimension)
    if group and not overview:
        layout = layouts.get('selected', {}).get(dimension, {}).get(group)
    if layout is None or (group and overview):
        return render_group(overview)
    values = dict(layout)
    summary = read_summary()
    rows = (summary.loc[summary['dimension'].eq(dimension) & summary['label'].eq(group)]
            if group else summary.loc[summary['dimension'].eq('overall')])
    values['financial_summary'] = {**values['financial_summary'], **runtime.records(rows)[0]}
    ratio = request.args.get('ratio', layout['ratio'])
    if ratio not in RATIOS:
        raise ValueError('Tỷ số tài chính không hợp lệ.')
    if ratio != layout['ratio']:
        variants = ratio_panels()
        if overview:
            panel = variants['overview'][ratio]
        elif group:
            panel = variants['selected'][dimension][group][ratio]
        else:
            panel = variants['segments'][dimension][ratio]
        values['financial_panels'] = list(layout['financial_panels'])
        values['financial_panels'][4 if overview else 3] = panel
    values['ratio'] = ratio
    values['history_options'] = {layout['history_metric']: layout['history_options'][layout['history_metric']]}
    return render_template('financial_dashboard.html', **values, financial_view=True,
                           plotly_enabled=True, snapshot_only=True,
                           active='dashboard' if overview else 'risk_dashboard')


def render_group(overview):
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
