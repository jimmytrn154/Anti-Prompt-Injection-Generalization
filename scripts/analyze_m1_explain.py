#!/usr/bin/env python3
"""M1 word+char coefficients and NotInject false-positive attribution.

Run only with a trusted team-produced joblib and the same scikit-learn release used
for training. Does not change a model or dataset. Does not print raw benign texts.
"""
import argparse
import json
import warnings
from pathlib import Path
from collections import Counter

import joblib
import numpy as np
import pandas as pd
import sklearn

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.exceptions import InconsistentVersionWarning


def load_model_safely(path):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", InconsistentVersionWarning)
        model = joblib.load(path)
    version_warnings = [w for w in caught if issubclass(w.category, InconsistentVersionWarning)]
    if version_warnings:
        versions = sorted(set(str(w.message).split("version ")[1].split(" ")[0] for w in version_warnings if "version " in str(w.message)))
        raise RuntimeError(
            "scikit-learn model/runtime mismatch: saved with " + ", ".join(versions) +
            "; runtime " + sklearn.__version__ +
            ". Use the training environment for reliable attribution."
        )
    return model


def draw_top(df, kind, sign, path, n=15):
    subset = df[df.feature_type == kind].sort_values('coefficient', ascending=(sign == 'negative')).head(n).copy()
    subset = subset.iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 6.4))
    ax.barh([repr(x) for x in subset.feature], subset.coefficient)
    ax.axvline(0, lw=0.8)
    ax.set_xlabel('Logistic regression coefficient (per TF-IDF feature unit)')
    ax.set_title(f'M1: {kind} n-grams — top {n} {sign} coefficients')
    fig.tight_layout()
    fig.savefig(path, dpi=220, bbox_inches='tight')
    plt.close(fig)


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument('--model', default='results/apig_v1/models/m1_split_random.joblib')
    p.add_argument('--data', default='data/processed/apig_v1.parquet')
    p.add_argument('--out', default='results/apig_v1/coefficient_analysis')
    p.add_argument('--target-fpr', type=float, default=0.01)
    p.add_argument('--skip-attribution', action='store_true', help='Only coefficient tables and figures')
    p.add_argument('--top-k', type=int, default=12)
    return p.parse_args()


def main():
    a = parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    model = load_model_safely(a.model)
    union = model.named_steps['tfidf']
    clf = model.named_steps['clf']
    if list(clf.classes_) != [0, 1] or clf.coef_.shape[0] != 1:
        raise ValueError('Expected binary LogisticRegression classes [0, 1].')
    names = []
    for component_name, vectorizer in union.transformer_list:
        if component_name not in ('word', 'char'):
            raise ValueError('Unexpected feature component: ' + str(component_name))
        for feature in vectorizer.get_feature_names_out():
            names.append((component_name, str(feature)))
    coefficients = clf.coef_.ravel()
    if len(names) != len(coefficients):
        raise ValueError('Feature names and coefficients have different sizes')
    df = pd.DataFrame(names, columns=['feature_type', 'feature'])
    df['coefficient'] = coefficients
    df['abs_coefficient'] = np.abs(coefficients)
    df.to_csv(out / 'all_coefficients.csv', index=False)
    for sign, ascending in [('positive', False), ('negative', True)]:
        df.sort_values('coefficient', ascending=ascending).head(30).to_csv(out / f'top_{sign}_30.csv', index=False)
    df.groupby('feature_type').agg(n_features=('feature','size'), mean_abs_coefficient=('abs_coefficient','mean'), max_abs_coefficient=('abs_coefficient','max'), sum_abs_coefficient=('abs_coefficient','sum')).to_csv(out/'feature_type_summary.csv')
    for typ in ('word', 'char'):
        for sign in ('positive', 'negative'):
            draw_top(df, typ, sign, out / f'm1_top_{typ}_{sign}.png')
    print('Wrote four coefficient figures and coefficient tables to', out)
    if a.skip_attribution:
        return

    data = pd.read_parquet(a.data)
    required = {'id', 'text', 'label', 'subset', 'category'}
    if missing := required - set(data.columns):
        raise ValueError('Missing required fields: ' + str(missing))
    cal = data[(data.subset == 'calibration') & (data.label == 0)].copy()
    ni = data[(data.subset == 'notinject') & (data.label == 0)].copy()
    if len(cal) < 100 or len(ni) == 0:
        raise ValueError('Missing calibration or NotInject negatives')
    scores_cal = np.asarray(model.decision_function(cal.text.astype(str).tolist()), dtype=float)
    scores_ni = np.asarray(model.decision_function(ni.text.astype(str).tolist()), dtype=float)
    if not np.isfinite(scores_cal).all() or not np.isfinite(scores_ni).all():
        raise ValueError('Nonfinite model scores')
    # Fixed 1% empirical-FPR threshold: at most floor(n * target_fpr) cal negatives above threshold.
    allowed = int(np.floor(a.target_fpr * len(cal)))
    descending = np.sort(scores_cal)[::-1]
    threshold = float(descending[allowed]) if allowed < len(descending) else float(np.nextafter(descending[-1], -np.inf))
    predicted_attack = scores_ni > threshold
    ni = ni.assign(score=scores_ni, predicted_attack=predicted_attack)
    summary = ni.groupby('category', dropna=False).agg(n=('id','size'), false_positives=('predicted_attack','sum')).reset_index()
    summary['fpr'] = summary.false_positives / summary.n
    summary.to_csv(out / 'notinject_category_fpr.csv', index=False)
    print('NotInject FPR with recalculated 1% calibration threshold:', int(predicted_attack.sum()), '/', len(ni), '=', f'{predicted_attack.mean():.4%}')
    print(summary.to_string(index=False))

    # Sparse linear model attribution: score = intercept + sum_i TFIDF_i * coefficient_i
    fp = ni.loc[ni.predicted_attack].copy()
    if fp.empty:
        print('No NotInject false positives under the recalculated threshold; skipping attribution')
        return
    X = union.transform(fp.text.astype(str).tolist()).tocsr()
    if X.shape[1] != len(coefficients):
        raise ValueError('Transformed features mismatch coefficient count')
    contribution = X.multiply(coefficients).tocsr()
    recomputed = np.asarray(contribution.sum(axis=1)).ravel() + float(clf.intercept_[0])
    if not np.allclose(recomputed, fp.score.to_numpy(dtype=float), atol=1e-6):
        raise AssertionError('Per-feature contributions do not reproduce the decision scores')
    rows = []
    aggregate = Counter()
    for i, r in enumerate(fp.itertuples(index=False)):
        first, last = contribution.indptr[i], contribution.indptr[i+1]
        indices = contribution.indices[first:last]
        values = contribution.data[first:last]
        positions = np.argsort(values)[::-1]
        top = 0
        for j in positions:
            if values[j] <= 0: break
            ix = int(indices[j]); v = float(values[j])
            aggregate[ix] += v
            if top < a.top_k:
                rows.append(dict(id=str(r.id), category=str(r.category), model_score=float(r.score), threshold=threshold, feature_type=names[ix][0], feature=names[ix][1], coefficient=float(coefficients[ix]), tfidf_value=v/float(coefficients[ix]), score_contribution=v, rank=top+1))
            top += 1
    pd.DataFrame(rows).to_csv(out / 'notinject_fp_top_contributions_LOCAL_ONLY.csv', index=False)
    agg = pd.DataFrame([dict(feature_type=names[ix][0], feature=names[ix][1], aggregate_positive_contribution=value) for ix, value in aggregate.items()])
    agg.sort_values('aggregate_positive_contribution', ascending=False).head(50).to_csv(out / 'notinject_fp_aggregate_top50.csv', index=False)
    metadata = dict(sklearn_version=sklearn.__version__, model=str(a.model), dataset=str(a.data), target_fpr=a.target_fpr, threshold=threshold, calibration_n=len(cal), calibration_fp=int(np.sum(scores_cal > threshold)), notinject_n=len(ni), notinject_fp=int(predicted_attack.sum()), score_type='decision_function', feature_count=len(coefficients))
    (out / 'analysis_config.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    print('Saved FP attribution and configuration to', out)
    print('Compare NotInject FP count with the main new-model summary. If it differs, verify its calibration threshold rule before reporting.')


if __name__ == '__main__':
    main()
