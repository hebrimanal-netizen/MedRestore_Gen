# -*- coding: utf-8 -*-
"""Perte de prédiction du bruit epsilon sur la validation, par dose.

La cible reste epsilon, pas le résidu r0.
Cette étape ne charge pas le split test et ne choisit pas un checkpoint
à partir du test. Le meilleur modèle n'est choisi que sur cette perte.
"""

from __future__ import annotations

from collections import defaultdict

import torch


@torch.no_grad()
def perte_bruit_validation(modele, diffusion, chargeur, appareil, lots_max: int) -> dict:
    modele.eval()
    sommes = defaultdict(float)
    comptes = defaultdict(int)
    for numero, lot in enumerate(chargeur):
        if numero >= lots_max:
            break
        # r0 est deja fourni : x0 n'entre pas dans la perte. On evite le transfert GPU.
        x0 = lot["x0"]
        y = lot["y"].to(appareil, non_blocking=True)
        r0 = lot["r0"].to(appareil, non_blocking=True)
        for position in range(y.shape[0]):
            dose = lot["dose"][position]
            perte = diffusion.perte(
                modele,
                x0[position : position + 1],
                y[position : position + 1],
                r0[position : position + 1],
            )
            sommes[dose] += float(perte)
            comptes[dose] += 1
            sommes["toutes"] += float(perte)
            comptes["toutes"] += 1
    return {dose: sommes[dose] / comptes[dose] for dose in sommes if comptes[dose]}
