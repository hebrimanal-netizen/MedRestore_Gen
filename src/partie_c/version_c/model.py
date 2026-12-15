# -*- coding: utf-8 -*-
"""U-Net conditionnel pour la prédiction du bruit de diffusion du résidu.

Entrées : r_t et y, concaténées sur le canal, plus l'embedding du pas t.
Conditionnement explicite : y est un canal d'entrée, pas un simple ajout
à la sortie. Sortie : un canal, epsilon_theta(r_t, y, t).
Le réseau ne prédit pas le résidu r0.
Les poids sont initialisés au hasard. Aucun poids de Version A ou B n'est chargé.
L'architecture interne reprend celle de Version B pour une comparaison
équitable (même capacité, mêmes canaux, même taille d'entrée 128).
La contrainte de contours n'ajoute aucun paramètre au réseau.
"""

from __future__ import annotations

import math

import torch
from torch import nn


def _groupes(canaux: int) -> int:
    for candidat in (8, 4, 2, 1):
        if canaux % candidat == 0:
            return candidat
    return 1


class EmbeddingTemporel(nn.Module):
    def __init__(self, dimension: int) -> None:
        super().__init__()
        self.dimension = dimension
        self.reseau = nn.Sequential(
            nn.Linear(dimension, dimension * 4),
            nn.SiLU(),
            nn.Linear(dimension * 4, dimension * 4),
        )

    def forward(self, t: torch.Tensor) -> torch.Tensor:
        moitie = self.dimension // 2
        exposant = -math.log(10000.0) * torch.arange(moitie, device=t.device, dtype=torch.float32) / moitie
        arguments = t.float()[:, None] * torch.exp(exposant)[None, :]
        sinusoide = torch.cat([arguments.sin(), arguments.cos()], dim=1)
        return self.reseau(sinusoide)


class BlocResidual(nn.Module):
    def __init__(self, canaux_entree: int, canaux_sortie: int, dimension_temps: int) -> None:
        super().__init__()
        self.norme1 = nn.GroupNorm(_groupes(canaux_entree), canaux_entree)
        self.conv1 = nn.Conv2d(canaux_entree, canaux_sortie, 3, padding=1)
        self.norme2 = nn.GroupNorm(_groupes(canaux_sortie), canaux_sortie)
        self.conv2 = nn.Conv2d(canaux_sortie, canaux_sortie, 3, padding=1)
        self.projection_temps = nn.Linear(dimension_temps * 4, canaux_sortie)
        if canaux_entree == canaux_sortie:
            self.raccourci = nn.Identity()
        else:
            self.raccourci = nn.Conv2d(canaux_entree, canaux_sortie, 1)

    def forward(self, x: torch.Tensor, temps: torch.Tensor) -> torch.Tensor:
        h = self.conv1(torch.nn.functional.silu(self.norme1(x)))
        h = h + self.projection_temps(torch.nn.functional.silu(temps))[:, :, None, None]
        h = self.conv2(torch.nn.functional.silu(self.norme2(h)))
        return h + self.raccourci(x)


class AttentionSpatiale(nn.Module):
    def __init__(self, canaux: int) -> None:
        super().__init__()
        self.norme = nn.GroupNorm(_groupes(canaux), canaux)
        self.qkv = nn.Conv2d(canaux, canaux * 3, 1)
        self.projection = nn.Conv2d(canaux, canaux, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        b, c, h, w = x.shape
        q, k, v = self.qkv(self.norme(x)).chunk(3, dim=1)
        q = q.reshape(b, c, h * w).transpose(1, 2)
        k = k.reshape(b, c, h * w)
        v = v.reshape(b, c, h * w).transpose(1, 2)
        poids = torch.softmax(torch.bmm(q, k) / math.sqrt(c), dim=-1)
        melange = torch.bmm(poids, v).transpose(1, 2).reshape(b, c, h, w)
        return x + self.projection(melange)


class UNetResiduelConditionnel(nn.Module):
    def __init__(
        self,
        canaux_base: int = 32,
        multiplicateurs: tuple = (1, 2, 4, 4),
        blocs_residuels: int = 2,
        dimension_temps: int = 128,
        attention_au_goulot: bool = True,
    ) -> None:
        super().__init__()
        self.temps = EmbeddingTemporel(dimension_temps)
        # 2 canaux : concat(r_t, y). Conditionnement explicite par y.
        self.entree = nn.Conv2d(2, canaux_base, 3, padding=1)
        canaux = canaux_base
        self.descendre = nn.ModuleList()
        self.canaux_sauts = []
        for niveau, multiplicateur in enumerate(multiplicateurs):
            sortie = canaux_base * multiplicateur
            for _ in range(blocs_residuels):
                self.descendre.append(BlocResidual(canaux, sortie, dimension_temps))
                canaux = sortie
                self.canaux_sauts.append(canaux)
            if niveau < len(multiplicateurs) - 1:
                self.descendre.append(nn.Conv2d(canaux, canaux, 3, stride=2, padding=1))
        self.milieu1 = BlocResidual(canaux, canaux, dimension_temps)
        self.attention = AttentionSpatiale(canaux) if attention_au_goulot else nn.Identity()
        self.milieu2 = BlocResidual(canaux, canaux, dimension_temps)
        self.monter = nn.ModuleList()
        for niveau, multiplicateur in enumerate(reversed(multiplicateurs)):
            sortie = canaux_base * multiplicateur
            for _ in range(blocs_residuels):
                saut = self.canaux_sauts.pop()
                self.monter.append(BlocResidual(canaux + saut, sortie, dimension_temps))
                canaux = sortie
            if niveau < len(multiplicateurs) - 1:
                self.monter.append(nn.Conv2d(canaux, canaux, 3, padding=1))
        self.sortie = nn.Sequential(
            nn.GroupNorm(_groupes(canaux), canaux),
            nn.SiLU(),
            nn.Conv2d(canaux, 1, 3, padding=1),
        )
        self._initialiser()

    def _initialiser(self) -> None:
        for module in self.modules():
            if isinstance(module, nn.Conv2d):
                nn.init.kaiming_normal_(module.weight, nonlinearity="relu")
                if module.bias is not None:
                    nn.init.zeros_(module.bias)
            elif isinstance(module, nn.Linear):
                nn.init.xavier_uniform_(module.weight)
                if module.bias is not None:
                    nn.init.zeros_(module.bias)

    def forward(self, r_t: torch.Tensor, y: torch.Tensor, t: torch.Tensor) -> torch.Tensor:
        """Prédit epsilon_theta(r_t, y, t) à partir de concat(r_t, y) et du pas t."""
        if r_t.shape != y.shape:
            raise ValueError(f"r_t {tuple(r_t.shape)} et y {tuple(y.shape)} doivent avoir la même forme.")
        temps = self.temps(t)
        h = self.entree(torch.cat([r_t, y], dim=1))
        sauts = []
        for couche in self.descendre:
            if isinstance(couche, BlocResidual):
                h = couche(h, temps)
                sauts.append(h)
            else:
                h = couche(h)
        h = self.milieu1(h, temps)
        h = self.attention(h)
        h = self.milieu2(h, temps)
        for couche in self.monter:
            if isinstance(couche, BlocResidual):
                h = torch.cat([h, sauts.pop()], dim=1)
                h = couche(h, temps)
            else:
                h = torch.nn.functional.interpolate(h, scale_factor=2, mode="nearest")
                h = couche(h)
        return self.sortie(h)


def compter_parametres(modele: nn.Module) -> int:
    return sum(parametre.numel() for parametre in modele.parameters())
