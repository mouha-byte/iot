"""Entraînement et évaluation du modèle IDS (Random Forest) + explicabilité SHAP.

Usage (depuis la racine du projet, venv activé) :
    python ids/train_ids.py                       # utilise tous les CSV de logs/datasets/
    python ids/train_ids.py a.csv b.csv ...       # ou une liste de CSV explicite

Produit :
    ids/ids_model.joblib            modèle utilisé par l'IDS temps réel
    logs/report/metrics.json        métriques à recopier dans le rapport
    logs/report/confusion_matrix.png
    logs/report/feature_importance.png
    logs/report/shap_summary.png
"""
import json
import sys
import time

import joblib
import matplotlib

matplotlib.use("Agg")  # pas d'écran sur la VM
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score, classification_report,
                             confusion_matrix, f1_score, precision_score, recall_score)
from sklearn.model_selection import cross_val_score, train_test_split

from config import LOGS, MODEL_PATH, REPORT_DIR
from extract_features import FEATURE_COLS
from shap_utils import attack_shap_values

def load_dataset(paths):
    frames = []
    for p in paths:
        df = pd.read_csv(p)
        print(f"  {p}: {len(df)} fenêtres (label={sorted(df['label'].unique().tolist())})")
        frames.append(df)
    df = pd.concat(frames, ignore_index=True).dropna(subset=FEATURE_COLS + ["label"])
    return df


def main():
    paths = sys.argv[1:] or sorted(str(p) for p in (LOGS / "datasets").glob("*.csv"))
    if not paths:
        sys.exit("Aucun CSV trouvé : lancez d'abord scripts/capture.sh (voir README).")
    print("Chargement du jeu de données :")
    df = load_dataset(paths)

    counts = df["label"].value_counts().to_dict()
    print(f"Total : {len(df)} fenêtres -> normal={counts.get(0, 0)} attaque={counts.get(1, 0)}")
    if len(counts) < 2 or min(counts.values()) < 5:
        sys.exit("Il faut au moins 5 fenêtres de chaque classe : capturez plus longtemps.")

    X, y = df[FEATURE_COLS], df["label"].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y)

    model = RandomForestClassifier(n_estimators=100, max_depth=10,
                                   class_weight="balanced", random_state=42, n_jobs=-1)
    t0 = time.perf_counter()
    model.fit(X_train, y_train)
    train_s = time.perf_counter() - t0
    model.set_params(n_jobs=1)  # en temps réel on prédit 1 fenêtre à la fois : pas de threads

    # Latence d'inférence mesurée fenêtre par fenêtre (comme en temps réel)
    sample = X_test.head(200)
    t0 = time.perf_counter()
    for i in range(len(sample)):
        model.predict(sample.iloc[[i]])
    latency_ms = (time.perf_counter() - t0) * 1000 / max(len(sample), 1)

    y_pred = model.predict(X_test)
    cv = cross_val_score(model, X, y, cv=min(5, min(counts.values())), scoring="f1")

    print("\n=== Rapport de classification ===")
    print(classification_report(y_test, y_pred, target_names=["Normal", "Attaque"], digits=3))
    cm = confusion_matrix(y_test, y_pred)
    print("Matrice de confusion :\n", cm)
    print(f"F1 validation croisée : {cv.mean():.3f} ± {cv.std():.3f}")
    print(f"Latence moyenne d'inférence : {latency_ms:.2f} ms / fenêtre")

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print(f"Modèle sauvegardé : {MODEL_PATH}")

    # ---------- Fichiers pour le rapport ----------
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    metrics = {
        "n_windows": int(len(df)), "n_normal": int(counts.get(0, 0)), "n_attack": int(counts.get(1, 0)),
        "accuracy": round(accuracy_score(y_test, y_pred), 4),
        "precision": round(precision_score(y_test, y_pred, zero_division=0), 4),
        "recall": round(recall_score(y_test, y_pred, zero_division=0), 4),
        "f1": round(f1_score(y_test, y_pred, zero_division=0), 4),
        "f1_cv_mean": round(float(cv.mean()), 4), "f1_cv_std": round(float(cv.std()), 4),
        "confusion_matrix": cm.tolist(),
        "inference_latency_ms": round(latency_ms, 3),
        "training_time_s": round(train_s, 3),
        "feature_importance": dict(zip(FEATURE_COLS, np.round(model.feature_importances_, 4).tolist())),
    }
    (REPORT_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2))

    ConfusionMatrixDisplay(cm, display_labels=["Normal", "Attaque"]).plot(cmap="Blues")
    plt.title("Matrice de confusion — IDS Random Forest")
    plt.savefig(REPORT_DIR / "confusion_matrix.png", dpi=150, bbox_inches="tight")
    plt.close()

    order = np.argsort(model.feature_importances_)
    plt.barh(np.array(FEATURE_COLS)[order], model.feature_importances_[order], color="#2563eb")
    plt.title("Importance des variables (Gini)")
    plt.savefig(REPORT_DIR / "feature_importance.png", dpi=150, bbox_inches="tight")
    plt.close()

    explainer = shap.TreeExplainer(model)
    X_shap = X_test.head(300)
    shap.summary_plot(attack_shap_values(explainer, X_shap), X_shap, show=False)
    plt.title("SHAP — contribution des variables à la classe « Attaque »")
    plt.savefig(REPORT_DIR / "shap_summary.png", dpi=150, bbox_inches="tight")
    plt.close()

    print(f"Métriques et graphiques pour le rapport : {REPORT_DIR}/")


if __name__ == "__main__":
    main()
