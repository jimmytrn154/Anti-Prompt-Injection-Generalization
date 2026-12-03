import joblib
import numpy as np
import pandas as pd
from pathlib import Path

MODEL = "results/apig_v1/models/m1_split_random.joblib"
OUT = Path("results/apig_v1/coefficient_analysis")
OUT.mkdir(parents=True, exist_ok=True)

model = joblib.load(MODEL)

features = model.named_steps["tfidf"]
clf = model.named_steps["clf"]

assert list(clf.classes_) == [0, 1]

rows = []
offset = 0

for name, vectorizer in features.transformer_list:
    names = vectorizer.get_feature_names_out()
    n = len(names)

    coefficients = clf.coef_[0][offset:offset+n]

    assert len(coefficients) == n

    for feature, coef in zip(names, coefficients):
        rows.append({
            "feature_type": name,
            "feature": feature,
            "coefficient": float(coef),
            "abs_coefficient": float(abs(coef))
        })

    print(f"{name}: {n:,} features")
    offset += n

assert offset == clf.coef_.shape[1]

df = pd.DataFrame(rows)

df.to_csv(OUT / "all_coefficients.csv", index=False)

positive = df.sort_values(
    "coefficient", ascending=False
).head(30)

negative = df.sort_values(
    "coefficient", ascending=True
).head(30)

positive.to_csv(OUT / "top_positive_30.csv", index=False)
negative.to_csv(OUT / "top_negative_30.csv", index=False)

summary = df.groupby("feature_type").agg(
    n_features=("feature", "size"),
    mean_abs_coefficient=("abs_coefficient", "mean"),
    max_abs_coefficient=("abs_coefficient", "max"),
    sum_abs_coefficient=("abs_coefficient", "sum")
)

summary.to_csv(OUT / "feature_type_summary.csv")

print("\n=== TOP POSITIVE (ATTACK) ===")
print(positive[["feature_type", "feature", "coefficient"]].head(20).to_string(index=False))

print("\n=== TOP NEGATIVE (BENIGN) ===")
print(negative[["feature_type", "feature", "coefficient"]].head(20).to_string(index=False))

print("\n=== FEATURE TYPE SUMMARY ===")
print(summary)

print("\nSaved analysis to:", OUT)
