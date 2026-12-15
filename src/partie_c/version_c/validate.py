# -*- coding: utf-8 -*-
"""Pertes de validation Version C, par dose.

Le meilleur checkpoint est choisi sur la perte totale de validation
L = L_diff + lambda_contours * L_contour, jamais sur le test.
Ce critère diffère de Version A et de Version B, qui sélectionnent sur
la perte de bruit (MSE de epsilon). Les deux pertes sont journalisées.
La cible DDPM reste epsilon.
Sobel de la perte de contours reste en FP32.
"""

from __future__ import annotations

from collections import defaultdict

import torch


@torch.no_grad()
def pertes_validation(modele, diffusion, chargeur, appareil, lots_max: int) -> dict:
    modele.eval()
    sommes = defaultdict(float)
    comptes = defaultdict(int)
    for numero, lot in enumerate(chargeur):
        if numero >= lots_max:
            break
        x0 = lot["x0"].to(appareil)
        y = lot["y"].to(appareil)
        r0 = lot["r0"].to(appareil)
        for position in range(x0.shape[0]):
            dose = lot["dose"][position]
            details = diffusion.composantes(
                modele,
                x0[position : position + 1],
                y[position : position + 1],
                r0[position : position + 1],
            )
            for nom in ("diffusion", "contours", "totale"):
                valeur = float(details[nom])
                sommes[f"{dose}_{nom}"] += valeur
                comptes[f"{dose}_{nom}"] += 1
                sommes[nom] += valeur
                comptes[nom] += 1
            sommes[dose] += float(details["totale"])
            comptes[dose] += 1
            sommes["toutes"] += float(details["totale"])
            comptes["toutes"] += 1
    return {cle: sommes[cle] / comptes[cle] for cle in sommes if comptes[cle]}
