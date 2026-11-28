"""Compatibilité SHAP : selon la version, shap_values() d'un RandomForest
renvoie une liste [classe0, classe1] ou un tableau (n, features, classes).
Cette fonction renvoie toujours la matrice (n, features) de la classe « attaque »."""
import numpy as np


def attack_shap_values(explainer, X):
    sv = explainer.shap_values(X)
    if isinstance(sv, list):
        return np.asarray(sv[1])
    sv = np.asarray(sv)
    if sv.ndim == 3:
        return sv[:, :, 1]
    return sv
