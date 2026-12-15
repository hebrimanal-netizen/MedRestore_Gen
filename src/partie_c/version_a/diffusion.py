# -*- coding: utf-8 -*-
"""Calendrier DDPM, processus direct, processus inverse et DDIM.

La perte d'entraînement est l'écart quadratique entre le bruit tiré et le
bruit prédit. La prédiction du résidu x - y n'est pas implémentée ici.
"""

from __future__ import annotations

import math

import torch
from torch import nn


def calendrier_lineaire(pas: int, beta_debut: float, beta_fin: float) -> torch.Tensor:
    return torch.linspace(beta_debut, beta_fin, pas)


def calendrier_cosinus(pas: int) -> torch.Tensor:
    """Calendrier cosinus de Nichol et Dhariwal, disponible sans remplacer le linéaire."""
    s = 0.008
    etapes = torch.arange(pas + 1, dtype=torch.float64)
    f = torch.cos((etapes / pas + s) / (1 + s) * math.pi / 2) ** 2
    alpha_bar = f / f[0]
    beta = 1 - alpha_bar[1:] / alpha_bar[:-1]
    return beta.clamp(1e-5, 0.999).float()


class DiffusionDDPM(nn.Module):
    def __init__(
        self,
        pas: int = 1000,
        calendrier: str = "lineaire",
        beta_debut: float = 1e-4,
        beta_fin: float = 0.02,
        espace: str = "image",
        clip_x0: bool = True,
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
        self.clip_x0 = clip_x0
        self.register_buffer("beta", beta)
        self.register_buffer("alpha", alpha)
        self.register_buffer("alpha_bar", alpha_bar)
        self.register_buffer("alpha_bar_precedent", alpha_bar_precedent)
        variance = beta * (1.0 - alpha_bar_precedent) / (1.0 - alpha_bar)
        self.register_buffer("variance_posterieure", variance)

    def vers_diffusion(self, image: torch.Tensor) -> torch.Tensor:
        if self.espace == "image":
            return image
        if self.espace == "centre":
            return image * 2.0 - 1.0
        raise ValueError(self.espace)

    def vers_image(self, tenseur: torch.Tensor) -> torch.Tensor:
        if self.espace == "image":
            return tenseur
        return (tenseur + 1.0) / 2.0

    def _extraire(self, tableau: torch.Tensor, t: torch.Tensor, forme) -> torch.Tensor:
        valeurs = tableau.gather(0, t.long())
        return valeurs.view(forme[0], *([1] * (len(forme) - 1)))

    def q_echantillon(self, x0: torch.Tensor, t: torch.Tensor, epsilon: torch.Tensor) -> torch.Tensor:
        """x_t = sqrt(alpha_bar_t) x0 + sqrt(1 - alpha_bar_t) epsilon."""
        alpha_bar = self._extraire(self.alpha_bar, t, x0.shape)
        return alpha_bar.sqrt() * x0 + (1.0 - alpha_bar).sqrt() * epsilon

    def predire_x0(self, x_t: torch.Tensor, t: torch.Tensor, epsilon: torch.Tensor) -> torch.Tensor:
        alpha_bar = self._extraire(self.alpha_bar, t, x_t.shape)
        x0 = (x_t - (1.0 - alpha_bar).sqrt() * epsilon) / alpha_bar.sqrt().clamp(min=1e-8)
        if self.clip_x0:
            if self.espace == "centre":
                x0 = x0.clamp(-1.0, 1.0)
            else:
                x0 = x0.clamp(0.0, 1.0)
        return x0

    def perte(self, modele, x0: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
        """L = MSE(epsilon_pred, epsilon), t tiré uniformément."""
        t = torch.randint(0, self.pas, (x0.shape[0],), device=x0.device)
        epsilon = torch.randn_like(x0)
        x_t = self.q_echantillon(x0, t, epsilon)
        prediction = modele(x_t, y, t)
        return torch.nn.functional.mse_loss(prediction, epsilon)

    def pas_inverse(self, modele, x_t: torch.Tensor, y: torch.Tensor, t_scalaire: int) -> torch.Tensor:
        """Un pas du processus inverse DDPM, conditionné par y."""
        t = torch.full((x_t.shape[0],), t_scalaire, device=x_t.device, dtype=torch.long)
        epsilon = modele(x_t, y, t)
        x0 = self.predire_x0(x_t, t, epsilon)
        alpha_bar = self._extraire(self.alpha_bar, t, x_t.shape)
        alpha_bar_prec = self._extraire(self.alpha_bar_precedent, t, x_t.shape)
        alpha = self._extraire(self.alpha, t, x_t.shape)
        beta = self._extraire(self.beta, t, x_t.shape)
        coef_x0 = beta * alpha_bar_prec.sqrt() / (1.0 - alpha_bar).clamp(min=1e-8)
        coef_xt = alpha.sqrt() * (1.0 - alpha_bar_prec) / (1.0 - alpha_bar).clamp(min=1e-8)
        moyenne = coef_x0 * x0 + coef_xt * x_t
        if t_scalaire == 0:
            return moyenne
        bruit = torch.randn_like(x_t)
        ecart = self._extraire(self.variance_posterieure, t, x_t.shape).clamp(min=1e-20).sqrt()
        return moyenne + ecart * bruit

    @torch.no_grad()
    def echantillonner(self, modele, y: torch.Tensor) -> torch.Tensor:
        """Processus inverse DDPM complet, en partant d'un bruit conditionné par y."""
        modele.eval()
        x = torch.randn_like(y)
        for t_scalaire in range(self.pas - 1, -1, -1):
            x = self.pas_inverse(modele, x, y, t_scalaire)
        return self.vers_image(x)

    @torch.no_grad()
    def echantillonner_ddim(self, modele, y: torch.Tensor, pas_ddim: int) -> torch.Tensor:
        """Inférence accélérée. N'est pas le processus d'entraînement de référence."""
        modele.eval()
        if pas_ddim < 2 or pas_ddim > self.pas:
            raise ValueError("Le nombre de pas DDIM doit être compris entre 2 et T.")
        indices = torch.linspace(0, self.pas - 1, pas_ddim, device=y.device).round().long()
        x = torch.randn_like(y)
        for position in range(pas_ddim - 1, -1, -1):
            t_scalaire = int(indices[position].item())
            t = torch.full((y.shape[0],), t_scalaire, device=y.device, dtype=torch.long)
            epsilon = modele(x, y, t)
            alpha_bar = self._extraire(self.alpha_bar, t, x.shape)
            x0 = self.predire_x0(x, t, epsilon)
            if position == 0:
                x = x0
            else:
                precedent = int(indices[position - 1].item())
                alpha_prec = self.alpha_bar[precedent]
                x = alpha_prec.sqrt() * x0 + (1.0 - alpha_prec).sqrt() * epsilon
        return self.vers_image(x)


def verifier_equations() -> dict:
    """Contrôles numériques du calendrier, du processus direct et de la perte."""
    diffusion = DiffusionDDPM(pas=1000, calendrier="lineaire", beta_debut=1e-4, beta_fin=0.02)
    beta = diffusion.beta
    alpha = diffusion.alpha
    alpha_bar = diffusion.alpha_bar
    if beta.shape != (1000,) or not torch.all((beta > 0) & (beta < 1)):
        raise AssertionError("Les beta ne forment pas un calendrier valide.")
    if not torch.allclose(alpha, 1 - beta):
        raise AssertionError("alpha doit valoir 1 - beta.")
    if not torch.allclose(alpha_bar, torch.cumprod(alpha, dim=0)):
        raise AssertionError("alpha_bar doit être le produit cumulé de alpha.")
    if not torch.all(alpha_bar[1:] < alpha_bar[:-1]):
        raise AssertionError("alpha_bar doit décroître.")
    x0 = torch.tensor([0.2, 0.8]).view(2, 1, 1, 1)
    epsilon = torch.tensor([0.5, -0.25]).view(2, 1, 1, 1)
    t = torch.tensor([0, 999])
    obtenu = diffusion.q_echantillon(x0, t, epsilon)
    attendu = alpha_bar[t].view(2, 1, 1, 1).sqrt() * x0 + (1 - alpha_bar[t]).view(2, 1, 1, 1).sqrt() * epsilon
    if not torch.allclose(obtenu, attendu):
        raise AssertionError("Le processus direct ne suit pas la formule.")
    x_t = obtenu
    x0_reconstruit = (x_t - (1 - alpha_bar[t]).view(2, 1, 1, 1).sqrt() * epsilon) / alpha_bar[t].view(2, 1, 1, 1).sqrt()
    if not torch.allclose(diffusion.predire_x0(x_t, t, epsilon), x0_reconstruit.clamp(0, 1)):
        raise AssertionError("La reconstruction de x0 à partir du bruit est incohérente.")

    class Identite(nn.Module):
        def forward(self, x_t, y, t):
            return torch.zeros_like(x_t)

    x0_lot = torch.zeros(2, 1, 8, 8)
    y = torch.zeros_like(x0_lot)
    torch.manual_seed(0)
    perte = diffusion.perte(Identite(), x0_lot, y)
    if not torch.isfinite(perte):
        raise AssertionError("La perte n'est pas finie.")
    court = DiffusionDDPM(pas=4, beta_debut=0.1, beta_fin=0.2)
    image = torch.rand(1, 1, 8, 8)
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
        "perte_identite": float(perte),
        "forme_ddpm": list(sortie.shape),
        "forme_ddim": list(sortie_ddim.shape),
    }


if __name__ == "__main__":
    print(verifier_equations())
