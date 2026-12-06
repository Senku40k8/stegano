"""Chargement / sauvegarde des images et accès aux composantes R, G, B.

Chaque composante R, G ou B d'un pixel est un « slot » qui peut porter 1 bit
(son bit de poids faible). Le canal alpha n'est jamais modifié, pour ne pas
altérer la transparence de l'image.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

from .errors import StegoError


class Carrier:
    """Image porteuse : pixels bruts modifiables + correspondance slot -> octet."""

    def __init__(self, image: Image.Image) -> None:
        self.mode = image.mode            # "RGB" ou "RGBA"
        self.size = image.size            # (largeur, hauteur)
        self.channels = 4 if image.mode == "RGBA" else 3
        self.data = bytearray(image.tobytes())

    @property
    def slots(self) -> int:
        """Nombre de bits cachables : 3 par pixel (R, G, B)."""
        width, height = self.size
        return width * height * 3

    def index(self, slot: int) -> int:
        """Position dans self.data de la composante numéro `slot` (alpha ignoré)."""
        if self.channels == 3:
            return slot
        return (slot // 3) * 4 + slot % 3

    def to_image(self) -> Image.Image:
        return Image.frombytes(self.mode, self.size, bytes(self.data))


def load(path: str) -> Carrier:
    """Ouvre une image et la normalise en RGB (ou RGBA si elle a de la transparence).

    Les PNG en palette, en niveaux de gris ou en 16 bits sont convertis : on
    travaille toujours sur 8 bits par composante.
    """
    try:
        image = Image.open(path)
        image.load()
    except FileNotFoundError:
        raise StegoError(f"Input file not found: {path}") from None
    except IsADirectoryError:
        raise StegoError(f"Input path is a directory: {path}") from None
    except OSError:
        raise StegoError(f"Cannot read image (unsupported or corrupted file): {path}") from None

    has_alpha = image.mode in ("RGBA", "LA", "PA") or "transparency" in image.info
    mode = "RGBA" if has_alpha else "RGB"
    if image.mode != mode:
        image = image.convert(mode)
    return Carrier(image)


def save(carrier: Carrier, path: str) -> None:
    """Enregistre toujours en PNG : un format avec perte (JPEG) détruirait les LSB."""
    target = Path(path)
    if target.suffix.lower() != ".png":
        raise StegoError(
            "Output file must have a .png extension "
            "(lossy formats like JPEG would destroy the hidden data)."
        )
    if target.parent != Path(""):
        target.parent.mkdir(parents=True, exist_ok=True)
    try:
        carrier.to_image().save(target, format="PNG")
    except OSError as exc:
        raise StegoError(f"Cannot write output image: {exc}") from None
