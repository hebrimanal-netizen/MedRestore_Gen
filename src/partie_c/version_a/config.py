# -*- coding: utf-8 -*-
"""Lecture de la configuration YAML de la version A."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass
class Configuration:
    graine: int
    appareil: str
    taille_image: int
    taille_source: int
    batch: int
    workers: int
    canaux_base: int
    multiplicateurs: tuple
    blocs_residuels: int
    attention_au_goulot: bool
    dimension_temps: int
    pas_diffusion: int
    calendrier: str
    beta_debut: float
    beta_fin: float
    espace: str
    clip_x0: bool
    optimiseur: str
    taux_apprentissage: float
    weight_decay: float
    epoques: int
    patience: int
    clip_gradient: float
    precision_mixte: bool
    intervalle_sauvegarde_secondes: int
    pas_ddim_figures: int
    dossier_sortie: str
    pin_memory: bool
    precision_mode: str
    pas_journal: int
    reserve_gio: float

    def vers_dict(self) -> dict:
        return {
            "graine": self.graine,
            "appareil": self.appareil,
            "taille_image": self.taille_image,
            "taille_source": self.taille_source,
            "batch": self.batch,
            "workers": self.workers,
            "canaux_base": self.canaux_base,
            "multiplicateurs": list(self.multiplicateurs),
            "blocs_residuels": self.blocs_residuels,
            "attention_au_goulot": self.attention_au_goulot,
            "dimension_temps": self.dimension_temps,
            "pas_diffusion": self.pas_diffusion,
            "calendrier": self.calendrier,
            "beta_debut": self.beta_debut,
            "beta_fin": self.beta_fin,
            "espace": self.espace,
            "clip_x0": self.clip_x0,
            "optimiseur": self.optimiseur,
            "taux_apprentissage": self.taux_apprentissage,
            "weight_decay": self.weight_decay,
            "epoques": self.epoques,
            "patience": self.patience,
            "clip_gradient": self.clip_gradient,
            "precision_mixte": self.precision_mixte,
            "intervalle_sauvegarde_secondes": self.intervalle_sauvegarde_secondes,
            "pas_ddim_figures": self.pas_ddim_figures,
            "dossier_sortie": self.dossier_sortie,
            "pin_memory": self.pin_memory,
            "precision_mode": self.precision_mode,
            "pas_journal": self.pas_journal,
            "reserve_gio": self.reserve_gio,
        }


def charger_configuration(chemin: Path) -> Configuration:
    with chemin.open(encoding="utf-8") as flux:
        brut = yaml.safe_load(flux)
    return Configuration(
        graine=int(brut["graine"]),
        appareil=str(brut["appareil"]),
        taille_image=int(brut["taille_image"]),
        taille_source=int(brut["taille_source"]),
        batch=int(brut["batch"]),
        workers=int(brut["workers"]),
        canaux_base=int(brut["canaux_base"]),
        multiplicateurs=tuple(int(v) for v in brut["multiplicateurs"]),
        blocs_residuels=int(brut["blocs_residuels"]),
        attention_au_goulot=bool(brut["attention_au_goulot"]),
        dimension_temps=int(brut["dimension_temps"]),
        pas_diffusion=int(brut["pas_diffusion"]),
        calendrier=str(brut["calendrier"]),
        beta_debut=float(brut["beta_debut"]),
        beta_fin=float(brut["beta_fin"]),
        espace=str(brut["espace"]),
        clip_x0=bool(brut["clip_x0"]),
        optimiseur=str(brut["optimiseur"]),
        taux_apprentissage=float(brut["taux_apprentissage"]),
        weight_decay=float(brut["weight_decay"]),
        epoques=int(brut["epoques"]),
        patience=int(brut["patience"]),
        clip_gradient=float(brut["clip_gradient"]),
        precision_mixte=bool(brut["precision_mixte"]),
        intervalle_sauvegarde_secondes=int(brut["intervalle_sauvegarde_secondes"]),
        pas_ddim_figures=int(brut["pas_ddim_figures"]),
        dossier_sortie=str(brut["dossier_sortie"]),
        pin_memory=bool(brut.get("pin_memory", False)),
        precision_mode=str(brut.get("precision_mode", "auto" if brut.get("precision_mixte") else "aucun")),
        pas_journal=int(brut.get("pas_journal", 20)),
        reserve_gio=float(brut.get("reserve_gio", 5)),
    )
