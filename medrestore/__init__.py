"""Paquet MedRestore Gen.

Ce fichier rend le dossier importable. Le travail réalisé ici s'arrête à
l'étape « Données et partition » de la fiche 04.
"""

# La fonction principale est importée pour qu'un notebook puisse l'appeler directement.
from medrestore.donnees_partition import executer_pipeline  # Pipeline réel : catalogue, téléchargement, HU, partition.

__all__ = ["executer_pipeline"]  # Liste publique limitée à cette étape, sans modèle ni bruit.
