# -*- coding: utf-8 -*-
"""Pertes Version C : diffusion sur epsilon, contours Sobel, perte totale.

La cible DDPM reste epsilon. La contrainte de contours compare les cartes
de gradient de l'image reconstruite x_hat et de la coupe CLEAN x.
Sobel est retenu parce qu'il est différentiable, local, peu coûteux en
128 x 128, et sensible aux interfaces anatomiques des CT.

Sobel et la perte de contours tournent en FP32, même lorsque l'AMP est
actif. L'autocast est désactivé autour de magnitude_sobel et de perte_contours.
Pendant l'apprentissage, x_hat n'est pas clampé : le gradient doit passer.
Les métriques d'évaluation, elles, calculent Sobel sur x_hat clampé [0, 1].
"""

from __future__ import annotations

from contextlib import contextmanager

import torch
from torch import nn


def _type_appareil(tenseur: torch.Tensor) -> str:
    nom = tenseur.device.type
    return nom if nom in ("cuda", "cpu", "mps") else "cpu"


@contextmanager
def hors_autocast(tenseur: torch.Tensor):
    """Désactive l'autocast pour forcer un calcul FP32."""
    with torch.autocast(device_type=_type_appareil(tenseur), enabled=False):
        yield


def noyaux_sobel(appareil: torch.device, dtype: torch.dtype = torch.float32) -> tuple[torch.Tensor, torch.Tensor]:
    kx = torch.tensor(
        [[-1.0, 0.0, 1.0], [-2.0, 0.0, 2.0], [-1.0, 0.0, 1.0]],
        device=appareil,
        dtype=dtype,
    ).view(1, 1, 3, 3)
    ky = torch.tensor(
        [[-1.0, -2.0, -1.0], [0.0, 0.0, 0.0], [1.0, 2.0, 1.0]],
        device=appareil,
        dtype=dtype,
    ).view(1, 1, 3, 3)
    return kx, ky


def magnitude_sobel(image: torch.Tensor) -> torch.Tensor:
    """|grad| = sqrt(Gx^2 + Gy^2 + eps). Image attendue en (B, 1, H, W).

    Le calcul est forcé en FP32, y compris sous autocast AMP.
    """
    if image.ndim != 4 or image.shape[1] != 1:
        raise ValueError(f"Sobel attend (B, 1, H, W), reçu {tuple(image.shape)}")
    with hors_autocast(image):
        image_fp32 = image.float()
        kx, ky = noyaux_sobel(image_fp32.device, torch.float32)
        gx = torch.nn.functional.conv2d(image_fp32, kx, padding=1)
        gy = torch.nn.functional.conv2d(image_fp32, ky, padding=1)
        return torch.sqrt(gx * gx + gy * gy + 1e-12)


def perte_diffusion(epsilon_pred: torch.Tensor, epsilon: torch.Tensor) -> torch.Tensor:
    """L_diff = MSE(epsilon_theta, epsilon). Ce n'est pas une perte sur r0."""
    return torch.nn.functional.mse_loss(epsilon_pred.float(), epsilon.float())


def perte_contours(x_hat: torch.Tensor, x_ref: torch.Tensor) -> torch.Tensor:
    """L_contour = moyenne |S(x_hat) - S(x)|, S magnitude de Sobel.

    x_hat est la reconstruction, jamais le bruit prédit.
    Le calcul est forcé en FP32, hors autocast.
    Pendant l'apprentissage, x_hat n'est pas borné dans [0, 1].
    """
    with hors_autocast(x_hat):
        return torch.mean(torch.abs(magnitude_sobel(x_hat) - magnitude_sobel(x_ref)))


def perte_totale(
    perte_diff: torch.Tensor,
    perte_cont: torch.Tensor,
    lambda_contours: float,
) -> torch.Tensor:
    """L = L_diff + lambda_contours * L_contour."""
    return perte_diff.float() + float(lambda_contours) * perte_cont.float()


class PertesVersionC(nn.Module):
    def __init__(self, lambda_contours: float = 0.1, methode_contours: str = "sobel") -> None:
        super().__init__()
        if methode_contours != "sobel":
            raise ValueError(f"Méthode de contours non implémentée : {methode_contours}")
        self.lambda_contours = float(lambda_contours)
        self.methode_contours = methode_contours

    def forward(
        self,
        epsilon_pred: torch.Tensor,
        epsilon: torch.Tensor,
        x_hat: torch.Tensor,
        x_ref: torch.Tensor,
    ) -> dict:
        diffusion = perte_diffusion(epsilon_pred, epsilon)
        contours = perte_contours(x_hat, x_ref)
        totale = perte_totale(diffusion, contours, self.lambda_contours)
        return {
            "diffusion": diffusion,
            "contours": contours,
            "totale": totale,
            "lambda_contours": self.lambda_contours,
        }
