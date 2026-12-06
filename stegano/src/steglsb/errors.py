"""Exceptions du programme. La CLI les traduit en messages et codes de sortie."""


class StegoError(Exception):
    """Erreur générique (fichier illisible, format invalide, etc.)."""


class CapacityError(StegoError):
    """Le secret est trop long pour l'image."""


class NoMessageError(StegoError):
    """Aucun message caché par ce programme n'a été trouvé dans l'image."""


class PasswordRequiredError(StegoError):
    """Le message est chiffré et aucun mot de passe n'a été fourni."""


class WrongPasswordError(StegoError):
    """Mot de passe incorrect ou données altérées."""
