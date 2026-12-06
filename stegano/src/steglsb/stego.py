"""Logique principale : format des données cachées, hide() et reveal().

Format écrit dans les LSB de l'image :

    En-tête (toujours dans les premières composantes, dans l'ordre) :
        magic    3 octets   b"SLB"    -> reconnaître une image produite par ce programme
        version  1 octet    1
        flags    1 octet    bit 0 = message chiffré
        length   4 octets   taille des données qui suivent (big-endian)
        salt    16 octets   uniquement si le message est chiffré

    Données (length octets) :
        - sans mot de passe : le secret encodé en UTF-8, juste après l'en-tête ;
        - avec mot de passe : nonce || AES-256-GCM(secret) || tag, réparti sur
          des composantes choisies pseudo-aléatoirement à partir du mot de passe.

La longueur est stockée explicitement : pas de caractère de fin, donc le
secret peut contenir n'importe quel caractère.
"""
from __future__ import annotations

import random
import struct
from typing import Optional, Sequence

from . import crypto
from .errors import CapacityError, NoMessageError, PasswordRequiredError, StegoError
from .image import Carrier
from .lsb import read_bytes, write_bytes

MAGIC = b"SLB"
VERSION = 1
FLAG_ENCRYPTED = 0x01

_HEADER = struct.Struct(">3sBBI")
HEADER_SIZE = _HEADER.size                       # 9 octets
ENC_HEADER_SIZE = HEADER_SIZE + crypto.SALT_SIZE  # 25 octets


def capacity(carrier: Carrier, encrypted: bool = False) -> int:
    """Taille maximale du secret (en octets UTF-8) que l'image peut contenir."""
    if encrypted:
        overhead = ENC_HEADER_SIZE + crypto.OVERHEAD
    else:
        overhead = HEADER_SIZE
    return max(0, carrier.slots // 8 - overhead)


def _scattered_slots(seed: int, start: int, total: int, count: int) -> Sequence[int]:
    """Choisit `count` composantes distinctes dans [start, total), ordre fixé par la graine."""
    return random.Random(seed).sample(range(start, total), count)


def hide(carrier: Carrier, secret: str, password: Optional[str] = None) -> int:
    """Cache `secret` dans `carrier` (modifié sur place). Retourne la taille du secret en octets."""
    plaintext = secret.encode("utf-8")
    encrypted = password is not None

    if len(plaintext) > capacity(carrier, encrypted):
        raise CapacityError("The secret string exceeds the maximum length supported by the image.")

    if not encrypted:
        header = _HEADER.pack(MAGIC, VERSION, 0, len(plaintext))
        data = header + plaintext
        write_bytes(carrier, range(len(data) * 8), data)
        return len(plaintext)

    salt = crypto.new_salt()
    key, seed = crypto.derive(password, salt)
    body_len = crypto.NONCE_SIZE + len(plaintext) + crypto.TAG_SIZE
    header = _HEADER.pack(MAGIC, VERSION, FLAG_ENCRYPTED, body_len) + salt
    body = crypto.encrypt(key, plaintext, associated_data=header)

    header_bits = len(header) * 8
    write_bytes(carrier, range(header_bits), header)
    write_bytes(carrier, _scattered_slots(seed, header_bits, carrier.slots, len(body) * 8), body)
    return len(plaintext)


def reveal(carrier: Carrier, password: Optional[str] = None) -> str:
    """Retrouve le secret caché dans `carrier`."""
    total = carrier.slots
    if total < HEADER_SIZE * 8:
        raise NoMessageError("No hidden message found in this image.")

    raw = read_bytes(carrier, range(HEADER_SIZE * 8), HEADER_SIZE)
    magic, version, flags, length = _HEADER.unpack(raw)
    if magic != MAGIC or version != VERSION:
        raise NoMessageError("No hidden message found in this image.")

    if flags & FLAG_ENCRYPTED:
        if total < ENC_HEADER_SIZE * 8:
            raise NoMessageError("No hidden message found in this image.")
        header_bits = ENC_HEADER_SIZE * 8
        salt = read_bytes(carrier, range(HEADER_SIZE * 8, header_bits), crypto.SALT_SIZE)
        if length * 8 > total - header_bits or length < crypto.OVERHEAD:
            raise StegoError("Hidden data is corrupted (invalid length).")
        if password is None:
            raise PasswordRequiredError(
                "The hidden message is encrypted: use -p <password> to reveal it."
            )
        key, seed = crypto.derive(password, salt)
        slots = _scattered_slots(seed, header_bits, total, length * 8)
        body = read_bytes(carrier, slots, length)
        plaintext = crypto.decrypt(key, body, associated_data=raw + salt)
    else:
        header_bits = HEADER_SIZE * 8
        if length * 8 > total - header_bits:
            raise StegoError("Hidden data is corrupted (invalid length).")
        plaintext = read_bytes(carrier, range(header_bits, header_bits + length * 8), length)

    try:
        return plaintext.decode("utf-8")
    except UnicodeDecodeError:
        raise StegoError("Hidden data is corrupted (not valid UTF-8 text).") from None
