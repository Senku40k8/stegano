"""Bonus : chiffrement du secret (AES-256-GCM) et dérivation de clé (PBKDF2).

Le mot de passe sert à deux choses :
  - les 32 premiers octets dérivés forment la clé AES-256 ;
  - les 32 octets suivants servent de graine pour choisir les pixels où le
    message est caché (ordre pseudo-aléatoire, cf. stego.py).
"""
from __future__ import annotations

import hashlib
import os
from typing import Tuple

from .errors import StegoError, WrongPasswordError

SALT_SIZE = 16
NONCE_SIZE = 12
TAG_SIZE = 16
OVERHEAD = NONCE_SIZE + TAG_SIZE   # octets ajoutés au secret par le chiffrement
KDF_ITERATIONS = 200_000


def new_salt() -> bytes:
    return os.urandom(SALT_SIZE)


def derive(password: str, salt: bytes) -> Tuple[bytes, int]:
    """Retourne (clé AES de 32 octets, graine entière pour l'ordre des pixels)."""
    material = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, KDF_ITERATIONS, dklen=64
    )
    return material[:32], int.from_bytes(material[32:], "big")


def _aesgcm(key: bytes):
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError:
        raise StegoError(
            "The -p/--password option requires the 'cryptography' package "
            "(pip install cryptography)."
        ) from None
    return AESGCM(key)


def encrypt(key: bytes, plaintext: bytes, associated_data: bytes) -> bytes:
    """Retourne nonce || texte chiffré || tag. L'en-tête est authentifié (AAD)."""
    nonce = os.urandom(NONCE_SIZE)
    return nonce + _aesgcm(key).encrypt(nonce, plaintext, associated_data)


def decrypt(key: bytes, blob: bytes, associated_data: bytes) -> bytes:
    aesgcm = _aesgcm(key)
    from cryptography.exceptions import InvalidTag

    try:
        return aesgcm.decrypt(blob[:NONCE_SIZE], blob[NONCE_SIZE:], associated_data)
    except InvalidTag:
        raise WrongPasswordError("Wrong password or corrupted data.") from None
