"""Substitution des bits de poids faible (LSB substitution).

Écriture : chaque bit du message remplace le dernier bit d'une composante.
    ex. composante 254 = 11111110, bit à cacher 1 -> 11111111 = 255
Lecture : on relit le dernier bit de chaque composante, dans le même ordre,
puis on regroupe les bits par 8 pour reformer les octets (bit de poids fort
en premier).
"""
from __future__ import annotations

from typing import Iterable

from .image import Carrier


def write_bytes(carrier: Carrier, slots: Iterable[int], payload: bytes) -> None:
    """Cache `payload` dans les composantes désignées par `slots` (8 slots par octet)."""
    data = carrier.data
    positions = iter(slots)
    for byte in payload:
        for shift in range(7, -1, -1):
            i = carrier.index(next(positions))
            bit = (byte >> shift) & 1
            data[i] = (data[i] & 0xFE) | bit


def read_bytes(carrier: Carrier, slots: Iterable[int], count: int) -> bytes:
    """Relit `count` octets depuis les composantes désignées par `slots`."""
    data = carrier.data
    positions = iter(slots)
    out = bytearray(count)
    for k in range(count):
        byte = 0
        for _ in range(8):
            byte = (byte << 1) | (data[carrier.index(next(positions))] & 1)
        out[k] = byte
    return bytes(out)
