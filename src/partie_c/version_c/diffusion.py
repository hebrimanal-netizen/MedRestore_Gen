# -*- coding: utf-8 -*-
"""DDPM résiduel conditionnel Version C.

Formulation identique à Version B :
    r0 = x - y
    r_t = sqrt(alpha_bar_t) * r0 + sqrt(1 - alpha_bar_t) * epsilon
    le réseau prédit epsilon_theta(r_t, y, t)
    reconstruction x_hat = y + r_hat_0

La cible de la perte DDPM est le bruit epsilon, jamais le résidu r0.
La reconstruction x_hat sert ensuite à la contrainte de contours.
Le calendrier est celui de Version B : T = 1000, linéaire, beta de 1e-4 à 0,02.
"""

from __future__ import annotations

import math

import torch
from torch import nn

from .losses import PertesVersionC


def calendrier_lineaire(pas: int, beta_debut: float, beta_fin: float) -> torch.Tensor:
    return torch.linspace(beta_debut, beta_fin, pas)


def calendrier_cosinus(pas: int) -> torch.Tensor:
    """Calendrier cosinus disponible. La référence reste le linéaire de Version B."""
    s = 0.008
    etapes = torch.arange(pas + 1, dtype=torch.float64)
    f = torch.cos((etapes / pas + s) / (1 + s) * math.pi / 2) ** 2
    alpha_bar = f / f[0]
    beta = 1 - alpha_bar[1:] / alpha_bar[:-1]
    return beta.clamp(1e-5, 0.999).float()


class DiffusionResiduelleContours(nn.Module):
    def __init__(
        self,
        pas: int = 1000,
        calendrier: str = "lineaire",
        beta_debut: float = 1e-4,
        beta_fin: float = 0.02,
        espace: str = "image",
        clip_r0: bool = True,
        borne_r0: float = 1.0,
        lambda_contours: float = 0.1,
        methode_contours: str = "sobel",
    ) -> None:
        super().__init__()
        if calendrier == "lineaire":
            beta = calendrier_lineaire(pas, beta_debut, beta_fin)
        elif calendrier == "cosinus":
            beta = calendrier_cosinus(pas)
        else:
            raise ValueError(f"Calendrier inconnu : {calendrier}")
        alpha = 1.0 - beta
        alpha_bar = torch.cumprod(alpha, dim=0)
        alpha_bar_precedent = torch.cat([torch.ones(1), alpha_bar[:-1]])
        self.pas = pas
        self.espace = espace
        self.clip_r0 = clip_r0
        self.borne_r0 = float(borne_r0)
        self.lambda_contours = float(lambda_contours)
        self.pertes = PertesVersionC(lambda_contours, methode_contours)
        self.register_buffer("beta", beta)
        self.register_buffer("alpha", alpha)
        self.register_buffer("alpha_bar", alpha_bar)
        self.register_buffer("alpha_bar_precedent", alpha_bar_precedent)
        variance = beta * (1.0 - alpha_bar_precedent) / (1.0 - alpha_bar)
        self.register_buffer("variance_posterieure", variance)

    def vers_diffusion_image(self, image: torch.Tensor) -> torch.Tensor:
        if self.espace == "image":
            return image
        if self.espace == "centre":
            return image * 2.0 - 1.0
        raise ValueError(self.espace)

    def vers_diffusion_residu(self, residu: torch.Tensor) -> torch.Tensor:
        if self.espace in ("image", "centre"):
            return residu
        raise ValueError(self.espace)

    def vers_image(self, tenseur: torch.Tensor) -> torch.Tensor:
        if self.espace == "image":
            return tenseur
        return (tenseur + 1.0) / 2.0

    def _extraire(self, tableau: torch.Tensor, t: torch.Tensor, forme) -> torch.Tensor:
        valeurs = tableau.gather(0, t.long())
        return valeurs.view(forme[0], *([1] * (len(forme) - 1)))

    def residu_observe(self, x0: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
        return x0 - y

    def q_echantillon(self, r0: torch.Tensor, t: torch.Tensor, epsilon: torch.Tensor) -> torch.Tensor:
        """r_t = sqrt(alpha_bar_t) * r0 + sqrt(1 - alpha_bar_t) * epsilon."""
        alpha_bar = self._extraire(self.alpha_bar, t, r0.shape)
        return alpha_bar.sqrt() * r0 + (1.0 - alpha_bar).sqrt() * epsilon

    def predire_r0(
        self,
        r_t: torch.Tensor,
        t: torch.Tensor,
        epsilon: torch.Tensor,
        clip: bool | None = None,
    ) -> torch.Tensor:
        """r_hat_0 à partir du bruit prédit. epsilon n'est pas le résidu."""
        alpha_bar = self._extraire(self.alpha_bar, t, r_t.shape)
        r0 = (r_t - (1.0 - alpha_bar).sqrt() * epsilon) / alpha_bar.sqrt().clamp(min=1e-8)
        appliquer_clip = self.clip_r0 if clip is None else clip
        if appliquer_clip:
            r0 = r0.clamp(-self.borne_r0, self.borne_r0)
        return r0

    def reconstruire(self, y: torch.Tensor, r_hat_0: torch.Tensor) -> torch.Tensor:
        """x_hat = y + r_hat_0."""
        return y + r_hat_0

    def composantes(
        self,
        modele,
        x0: torch.Tensor,
        y: torch.Tensor,
        r0: torch.Tensor | None = None,
        t: torch.Tensor | None = None,
        epsilon: torch.Tensor | None = None,
    ) -> dict:
        """Calcule L_diff, L_contour et L_totale, plus x_hat et r_hat_0."""
        y_d = self.vers_diffusion_image(y)
        x_d = self.vers_diffusion_image(x0)
        if r0 is None:
            residu = self.residu_observe(x_d, y_d)
        else:
            residu = self.vers_diffusion_residu(r0)
        if t is None:
            t = torch.randint(0, self.pas, (residu.shape[0],), device=residu.device)
        if epsilon is None:
            epsilon = torch.randn_like(residu)
        r_t = self.q_echantillon(residu, t, epsilon)
        prediction = modele(r_t, y_d, t)
        # Reconstruction d'entraînement sans clip, pour laisser passer le gradient.
        r_hat = self.predire_r0(r_t, t, prediction, clip=False)
        x_hat = self.reconstruire(y_d, r_hat)
        details = self.pertes(prediction, epsilon, x_hat, x_d)
        details.update(
            {
                "t": t,
                "epsilon": epsilon,
                "r_t": r_t,
                "epsilon_pred": prediction,
                "r_hat_0": r_hat,
                "x_hat": x_hat,
            }
        )
        return details

    def perte(
        self,
        modele,
        x0: torch.Tensor,
        y: torch.Tensor,
        r0: torch.Tensor | None = None,
    ) -> torch.Tensor:
        """Retourne L_totale = L_diff + lambda_contours * L_contour."""
        return self.composantes(modele, x0, y, r0)["totale"]

    def pas_inverse(self, modele, r_t: torch.Tensor, y: torch.Tensor, t_scalaire: int) -> torch.Tensor:
        t = torch.full((r_t.shape[0],), t_scalaire, device=r_t.device, dtype=torch.long)
        epsilon = modele(r_t, y, t)
        r0 = self.predire_r0(r_t, t, epsilon)
        alpha_bar = self._extraire(self.alpha_bar, t, r_t.shape)
        alpha_bar_prec = self._extraire(self.alpha_bar_precedent, t, r_t.shape)
        alpha = self._extraire(self.alpha, t, r_t.shape)
        beta = self._extraire(self.beta, t, r_t.shape)
        coef_r0 = beta * alpha_bar_prec.sqrt() / (1.0 - alpha_bar).clamp(min=1e-8)
        coef_rt = alpha.sqrt() * (1.0 - alpha_bar_prec) / (1.0 - alpha_bar).clamp(min=1e-8)
        moyenne = coef_r0 * r0 + coef_rt * r_t
        if t_scalaire == 0:
            return moyenne
        bruit = torch.randn_like(r_t)
        ecart = self._extraire(self.variance_posterieure, t, r_t.shape).clamp(min=1e-20).sqrt()
        return moyenne + ecart * bruit

    @torch.no_grad()
    def echantillonner_residu(self, modele, y: torch.Tensor) -> torch.Tensor:
        modele.eval()
        y_d = self.vers_diffusion_image(y)
        r = torch.randn_like(y_d)
        for t_scalaire in range(self.pas - 1, -1, -1):
            r = self.pas_inverse(modele, r, y_d, t_scalaire)
        return r

    @torch.no_grad()
    def echantillonner(self, modele, y: torch.Tensor) -> torch.Tensor:
        r_hat = self.echantillonner_residu(modele, y)
        x_hat = self.reconstruire(self.vers_diffusion_image(y), r_hat)
        return self.vers_image(x_hat).clamp(0.0, 1.0)

    @torch.no_grad()
    def echantillonner_ddim(self, modele, y: torch.Tensor, pas_ddim: int) -> torch.Tensor:
        modele.eval()
        if pas_ddim < 2 or pas_ddim > self.pas:
            raise ValueError("Le nombre de pas DDIM doit être compris entre 2 et T.")
        y_d = self.vers_diffusion_image(y)
        indices = torch.linspace(0, self.pas - 1, pas_ddim, device=y.device).round().long()
        r = torch.randn_like(y_d)
        for position in range(pas_ddim - 1, -1, -1):
            t_scalaire = int(indices[position].item())
            t = torch.full((y_d.shape[0],), t_scalaire, device=y.device, dtype=torch.long)
            epsilon = modele(r, y_d, t)
            alpha_bar = self._extraire(self.alpha_bar, t, r.shape)
            r0 = self.predire_r0(r, t, epsilon)
            if position == 0:
                r = r0
            else:
                precedent = int(indices[position - 1].item())
                alpha_prec = self.alpha_bar[precedent]
                r = alpha_prec.sqrt() * r0 + (1.0 - alpha_prec).sqrt() * epsilon
        x_hat = self.reconstruire(y_d, r)
        return self.vers_image(x_hat).clamp(0.0, 1.0)


def verifier_equations() -> dict:
    diffusion = DiffusionResiduelleContours(pas=1000, calendrier="lineaire", beta_debut=1e-4, beta_fin=0.02)
    beta = diffusion.beta
    alpha = diffusion.alpha
    alpha_bar = diffusion.alpha_bar
    if int(diffusion.pas) != 1000:
        raise AssertionError("Le nombre de pas doit être 1000, comme Version B.")
    if beta.shape != (1000,) or not torch.all((beta > 0) & (beta < 1)):
        raise AssertionError("Les beta ne forment pas un calendrier valide.")
    if not torch.allclose(alpha, 1 - beta):
        raise AssertionError("alpha doit valoir 1 - beta.")
    if not torch.allclose(alpha_bar, torch.cumprod(alpha, dim=0)):
        raise AssertionError("alpha_bar doit être le produit cumulé de alpha.")
    x0 = torch.tensor([0.2, 0.8]).view(2, 1, 1, 1)
    y = torch.tensor([0.5, 0.1]).view(2, 1, 1, 1)
    r0 = diffusion.residu_observe(x0, y)
    if not torch.allclose(r0, x0 - y):
        raise AssertionError("r0 doit valoir x - y.")
    epsilon = torch.tensor([0.5, -0.25]).view(2, 1, 1, 1)
    t = torch.tensor([0, 999])
    obtenu = diffusion.q_echantillon(r0, t, epsilon)
    attendu = alpha_bar[t].view(2, 1, 1, 1).sqrt() * r0 + (1 - alpha_bar[t]).view(2, 1, 1, 1).sqrt() * epsilon
    if not torch.allclose(obtenu, attendu):
        raise AssertionError("Le processus direct résiduel ne suit pas la formule.")
    x_hat = diffusion.reconstruire(y, r0)
    if not torch.allclose(x_hat, x0):
        raise AssertionError("x_hat = y + r0 doit retrouver x.")

    class Identite(nn.Module):
        def forward(self, r_t, y, t):
            return torch.zeros_like(r_t)

    x0_lot = torch.rand(2, 1, 8, 8)
    y_lot = torch.rand_like(x0_lot)
    torch.manual_seed(0)
    details = diffusion.composantes(Identite(), x0_lot, y_lot)
    if not torch.isfinite(details["totale"]):
        raise AssertionError("La perte totale n'est pas finie.")
    attendue = details["diffusion"] + diffusion.lambda_contours * details["contours"]
    if not torch.allclose(details["totale"], attendue):
        raise AssertionError("La perte totale ne suit pas L_diff + lambda * L_contour.")
    court = DiffusionResiduelleContours(pas=4, beta_debut=0.1, beta_fin=0.2, clip_r0=False)
    condition = torch.rand(1, 1, 8, 8)
    sortie = court.echantillonner(Identite(), condition)
    if sortie.shape != condition.shape or not torch.isfinite(sortie).all():
        raise AssertionError("L'échantillonnage DDPM court a échoué.")
    sortie_ddim = diffusion.echantillonner_ddim(Identite(), condition, pas_ddim=4)
    if sortie_ddim.shape != condition.shape or not torch.isfinite(sortie_ddim).all():
        raise AssertionError("L'échantillonnage DDIM a échoué.")
    return {
        "pas": 1000,
        "beta_0": float(beta[0]),
        "beta_dernier": float(beta[-1]),
        "alpha_bar_0": float(alpha_bar[0]),
        "alpha_bar_dernier": float(alpha_bar[-1]),
        "perte_diffusion": float(details["diffusion"]),
        "perte_contours": float(details["contours"]),
        "perte_totale": float(details["totale"]),
        "forme_ddpm": list(sortie.shape),
        "forme_ddim": list(sortie_ddim.shape),
        "cible_perte": "epsilon",
        "cible_residuelle": "r0 = x - y",
        "contrainte": "sobel",
    }
