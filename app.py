from datetime import datetime, timezone
from functools import lru_cache
import json

from flask import Flask, abort, jsonify, redirect, render_template, request, send_file
import pandas as pd

from web import request_helpers, research_snapshot, runtime
from web.file_transfer import read_profile_file
from web.presentation import register_template_filters
from web.scoring_routes import model_evaluation_image, model_info

app = Flask(__name__, template_folder='web/templates', static_folder='web/static')
app.config['MAX_CONTENT_LENGTH'] = 1024 * 1024
register_template_filters(app)
app.add_url_rule('/model', view_func=model_info)
app.add_url_rule('/model/evaluation.png', view_func=model_evaluation_image)


@lru_cache(maxsize=1)
def profiles():
    source = runtime.ROOT / 'deploy_data/demo_profiles.csv'
    return pd.read_csv(source, index_col='SK_ID_CURR', float_precision='round_trip',
                       dtype={column: str for column in runtime.model.categorical},
                       keep_default_na=False, na_values=[''])


@app.context_processor
def demo_context():
    return {'home_endpoint': 'dashboard', 'cohort_url': request_helpers.cohort_url,
            'file_demo': True, 'model_family': runtime.model.family,
            'model_version': runtime.model.version, 'model_threshold': runtime.model.threshold,
            'credit_states': runtime.CREDIT_STATES, 'plotly_asset_version': runtime.plotly.__version__,
            'viewed_at': datetime.now(timezone.utc).replace(tzinfo=None)}


@lru_cache(maxsize=1)
def dashboard_layouts():
    source = runtime.ROOT / 'deploy_data/dashboard_layout.json'
    return json.loads(source.read_text(encoding='utf-8'))


def render_dashboard(overview):
    dimension = request.args.get('segment', 'credit_band')
    layout = dashboard_layouts().get('overview' if overview else dimension)
    group = request.args.get('finance_group')
    if group and not overview:
        layout = dashboard_layouts().get('selected', {}).get(dimension, {}).get(group)
    if layout is None or (group and overview):
        return research_snapshot.render(overview=overview)
    values = dict(layout)
    summary = research_snapshot.read_summary()
    if group:
        rows = summary.loc[summary['dimension'].eq(dimension) & summary['label'].eq(group)]
    else:
        rows = summary.loc[summary['dimension'].eq('overall')]
    if not rows.empty:
        values['financial_summary'] = {**values['financial_summary'],
                                       **runtime.records(rows)[0]}
    for key, selected in [('ratio_options', 'ratio'), ('history_options', 'history_metric')]:
        values[key] = {values[selected]: values[key][values[selected]]}
    return render_template('financial_dashboard.html', **values, financial_view=True,
                           plotly_enabled=True, active='dashboard' if overview else 'risk_dashboard')


@app.get('/')
def dashboard():
    return render_dashboard(overview=True)


@app.get('/risk')
def risk_dashboard():
    return render_dashboard(overview=False)


@app.get('/vendor/plotly.min.js')
def plotly_javascript():
    if request.environ.get('HTTP_X_VERCEL_ID'):
        return redirect('/vendor-assets/plotly.min.js')
    return send_file(runtime.PLOTLY_JS, mimetype='text/javascript')


@app.get('/applications')
def applications():
    cases = profiles()
    details = cases[['AMT_CREDIT', 'AMT_INCOME_TOTAL']].rename(
        columns={'AMT_CREDIT': 'credit', 'AMT_INCOME_TOTAL': 'income'}).reset_index()
    return render_template('file_demo.html', active='applications', details=runtime.records(details), starter=cases.index[cases['cohort'].eq('starter')].tolist(),
                           reserve=cases.index[cases['cohort'].eq('reserve')].tolist())


@app.post('/api/demo/import')
def import_profiles():
    upload = request.files.get('file')
    if not upload or not upload.filename:
        abort(400, 'Chọn file CSV hoặc Excel.')
    frame = read_profile_file(upload)
    if 'source_application_id' not in frame.columns or not 1 <= len(frame) <= 300:
        abort(400, 'File cần cột source_application_id và từ 1 đến 300 dòng.')
    ids = [runtime.positive_id(value) for value in frame['source_application_id']]
    if len(set(ids)) != len(ids):
        abort(400, 'File có mã hồ sơ trùng.')
    cases = profiles()
    if not set(ids).issubset(cases.index[cases['cohort'].eq('reserve')]):
        abort(400, 'File chỉ được chứa mã hồ sơ dự phòng.')
    return jsonify(ids=ids)


@app.post('/api/demo/score/<int:source_id>')
def score(source_id):
    cases = profiles()
    if source_id not in cases.index:
        abort(404, 'Mã hồ sơ không có trong bản demo.')
    features = cases.loc[[source_id], runtime.model.feature_order]
    result = runtime.model.predict(runtime.model.prepareInput(features)).iloc[0]
    return jsonify(score=float(result['score']), threshold=float(result['threshold']),
                   alert=bool(result['alert']))


@app.errorhandler(ValueError)
def invalid_input(error):
    return jsonify(error=str(error)), 400


@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(413)
def request_error(error):
    return jsonify(error=error.description), error.code
