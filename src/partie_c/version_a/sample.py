# -*- coding: utf-8 -*-
"""Échantillonnage conditionnel et planche CLEAN / bruitée / restaurée."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch

from .metrics import psnr, rmse, ssim


@torch.no_grad()
def restaurer(modele, diffusion, y: torch.Tensor, methode: str, pas_ddim: int) -> torch.Tensor:
    y_diffusion = diffusion.vers_diffusion(y)
    if methode == "ddpm":
        return diffusion.echantillonner(modele, y_diffusion).clamp(0, 1)
    if methode == "ddim":
        return diffusion.echantillonner_ddim(modele, y_diffusion, pas_ddim).clamp(0, 1)
    raise ValueError(methode)


def sauver_planche(chemin: Path, propre, bruitee, restauree, titre: str) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    images = [propre, bruitee, restauree]
    noms = ["CLEAN", "CT dégradée", "Restaurée"]
    figure, axes = plt.subplots(1, 3, figsize=(9, 3.4))
    for axe, image, nom in zip(axes, images, noms):
        axe.imshow(image.detach().cpu().float().numpy().squeeze(), cmap="gray", vmin=0, vmax=1)
        axe.set_title(nom)
        axe.axis("off")
    figure.suptitle(titre, y=0.98)
    figure.tight_layout(rect=(0, 0, 1, 0.92))
    try:
        figure.savefig(chemin, dpi=140)
    except OSError:
        plt.close(figure)
        raise
    plt.close(figure)


def decrire_restauration(propre, bruitee, restauree) -> dict:
    return {
        "psnr": psnr(propre, restauree),
        "ssim": ssim(propre, restauree),
        "rmse": rmse(propre, restauree),
        "psnr_dose": psnr(propre, bruitee),
        "ssim_dose": ssim(propre, bruitee),
        "rmse_dose": rmse(propre, bruitee),
        "finie": bool(torch.isfinite(restauree).all()),
        "forme": list(restauree.shape),
    }


def _enregistrer(figure, chemin: Path) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    try:
        figure.savefig(chemin, dpi=140, bbox_inches="tight")
    except OSError:
        plt.close(figure)
        raise
    plt.close(figure)


def sauver_planche_evaluation(chemin: Path, propre, bruitee, restauree, titre: str) -> None:
    """CLEAN, NOISY, RESTORED et carte d'erreur absolue, échelle [0, 1]."""
    erreur = (restauree - propre).detach().cpu().float().abs().squeeze()
    images = [
        propre.detach().cpu().float().squeeze(),
        bruitee.detach().cpu().float().squeeze(),
        restauree.detach().cpu().float().squeeze(),
        erreur,
    ]
    noms = ["CLEAN", "NOISY", "RESTORED", "|CLEAN-RESTORED|"]
    figure, axes = plt.subplots(1, 4, figsize=(12.6, 3.6))
    for axe, image, nom in zip(axes, images, noms):
        tableau = image.numpy()
        if nom.startswith("|"):
            trace = axe.imshow(tableau, cmap="magma", vmin=0, vmax=1)
            figure.colorbar(trace, ax=axe, fraction=0.046, pad=0.04)
        else:
            axe.imshow(tableau, cmap="gray", vmin=0, vmax=1)
        axe.set_title(nom)
        axe.axis("off")
    figure.suptitle(titre, y=1.03)
    figure.tight_layout()
    _enregistrer(figure, chemin)


def sauver_carte_erreur(chemin: Path, propre, restauree, titre: str) -> None:
    """Carte |CLEAN − RESTORED| dans l'échelle [0, 1], sans rééchelonnement local."""
    erreur = (restauree - propre).detach().cpu().float().abs().squeeze()
    figure, axe = plt.subplots(figsize=(4.4, 3.8))
    trace = axe.imshow(erreur.numpy(), cmap="magma", vmin=0, vmax=1)
    axe.set_title(titre)
    axe.axis("off")
    figure.colorbar(trace, ax=axe, fraction=0.046, pad=0.04)
    figure.tight_layout()
    _enregistrer(figure, chemin)
