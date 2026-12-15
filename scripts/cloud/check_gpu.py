# -*- coding: utf-8 -*-
"""Décrit CUDA et le GPU. N'installe rien et ne lance pas d'entraînement.

Sans GPU, le script se termine avec le statut CUDA_ABSENT.
Avec --exiger-cuda, il s'arrête en erreur si CUDA n'est pas utilisable.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import torch


def decrire(chemin_disque: Path) -> dict:
    usage = shutil.disk_usage(chemin_disque if chemin_disque.exists() else chemin_disque.parent)
    info = {
        "torch": torch.__version__,
        "cuda_version": torch.version.cuda,
        "cuda_disponible": bool(torch.cuda.is_available()),
        "nombre_gpu": int(torch.cuda.device_count()),
        "gpu": None,
        "vram_octets": None,
        "bf16": False,
        "disque": str(chemin_disque),
        "disque_libre_octets": usage.free,
        "disque_total_octets": usage.total,
    }
    if torch.cuda.is_available():
        proprietes = torch.cuda.get_device_properties(0)
        info["gpu"] = torch.cuda.get_device_name(0)
        info["vram_octets"] = int(proprietes.total_memory)
        info["capacite"] = f"{proprietes.major}.{proprietes.minor}"
        info["bf16"] = bool(torch.cuda.is_bf16_supported())
    return info


def main() -> None:
    analyseur = argparse.ArgumentParser()
    analyseur.add_argument("--exiger-cuda", action="store_true")
    analyseur.add_argument("--disque", default=".")
    arguments = analyseur.parse_args()
    info = decrire(Path(arguments.disque))
    print(json.dumps(info, indent=2, ensure_ascii=False))
    if info["cuda_disponible"]:
        print(
            f"GPU {info['gpu']} VRAM {info['vram_octets']} "
            f"CUDA {info['cuda_version']} PyTorch {info['torch']} BF16 {info['bf16']}"
        )
        return
    print("CUDA_ABSENT : cette installation ne voit pas de GPU NVIDIA.")
    if arguments.exiger_cuda:
        raise SystemExit(2)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    main()
