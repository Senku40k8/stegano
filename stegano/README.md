# Travail Pratique #3: Stéganographie

## Auteurs
- XXXX00000000, Pellé, Victor
- XXXX00000000, Nom, Prénom

## Compatibilité

Python - 3.8 ou plus récent (testé avec Python 3.12.3)

Dépendances : [Pillow](https://pypi.org/project/pillow/) (lecture/écriture des PNG) et [cryptography](https://pypi.org/project/cryptography/) (uniquement pour l'option bonus `-p`).
Aucune librairie de stéganographie n'est utilisée : toute la substitution LSB est implémentée dans `src/steglsb/`.

> La librairie Python interdite `stegano` n'est **pas** utilisée. Le paquet de ce projet s'appelle `steglsb`. Seule la **commande** installée s'appelle `stegano`, comme demandé dans l'énoncé.

## Utilisation

### Prérequis

- Python ≥ 3.8 : https://www.python.org/downloads/
- `pip` (fourni avec Python)

### Installation (recommandée)

Depuis la racine du dossier `stegano/` :

```bash
pip install ./src
```

Cette commande installe les dépendances et crée la commande `stegano`.
Si la commande n'est pas trouvée ensuite, vérifier que le dossier des scripts Python est dans le `PATH`, ou utiliser la méthode sans installation ci-dessous.

### Sans installation

```bash
pip install -r src/requirements.txt
python src/main.py <commande> ...
```

`python src/main.py` s'utilise exactement comme `stegano` (mêmes commandes, mêmes arguments).

### Cacher un secret

```bash
stegano hide -i input/paysage.png -o output/paysage.png -s "Bonjour depuis Chicoutimi ! Clé : 8INF138 ❄️"
```

Si le secret est trop long pour l'image :

```
$ stegano hide -i input/petite.png -o output/petite.png -s "Ce texte est beaucoup trop long pour une image de 8x5 pixels"
/!\ The secret string exceeds the maximum length supported by the image.
```

### Révéler un secret

```
$ stegano reveal output/paysage.png
secret message is: "Bonjour depuis Chicoutimi ! Clé : 8INF138 ❄️"
```

### Images fournies

| Entrée (`input/`)      | Sortie (`output/`)     | Commande pour révéler                                  |
|------------------------|------------------------|--------------------------------------------------------|
| `paysage.png`          | `paysage.png`          | `stegano reveal output/paysage.png`                    |
| `logo_transparent.png` | `logo_transparent.png` | `stegano reveal output/logo_transparent.png`           |
| `palette.png`          | `palette_chiffre.png`  | `stegano reveal output/palette_chiffre.png -p uqac2026` |
| `petite.png` (8x5)     | aucune (trop petite)   | sert à démontrer le message d'erreur de capacité       |

## Fonctionnement

Chaque composante R, G et B d'un pixel porte 1 bit du message dans son bit de poids faible (LSB substitution). Une composante change donc au maximum de ±1, ce qui est invisible à l'œil. Une image de L × H pixels peut porter L × H × 3 bits.

Le canal alpha n'est jamais modifié : la transparence est conservée. Les PNG en palette, en niveaux de gris ou en 16 bits sont convertis en RGB/RGBA 8 bits avant traitement. L'image de sortie est toujours enregistrée en PNG (format sans perte) et s'ouvre normalement.

### Format des données cachées

| Champ   | Taille     | Rôle                                                            |
|---------|------------|-----------------------------------------------------------------|
| magic   | 3 octets   | `SLB` : reconnaît une image produite par ce programme           |
| version | 1 octet    | version du format (1)                                           |
| flags   | 1 octet    | bit 0 = message chiffré                                         |
| length  | 4 octets   | taille des données qui suivent                                  |
| salt    | 16 octets  | seulement si le message est chiffré                             |
| données | `length`   | le secret en UTF-8 (ou nonce + secret chiffré + tag)            |

Stocker la longueur au lieu d'un caractère de fin permet de cacher n'importe quel texte, accents et emojis compris (encodage UTF-8). La capacité est donc calculée en **octets** et non en caractères : un « é » occupe 2 octets.

## Fonctionnalités bonus

### 1. Chiffrement du secret : `-p <mot de passe>`

```bash
stegano hide -i input/palette.png -o output/palette_chiffre.png -s "Message chiffré en AES-256-GCM" -p uqac2026
stegano reveal output/palette_chiffre.png -p uqac2026
```

- Le secret est chiffré avec **AES-256-GCM**. La clé est dérivée du mot de passe avec **PBKDF2-HMAC-SHA256** (200 000 itérations, sel aléatoire de 16 octets).
- GCM authentifie aussi l'en-tête : un mauvais mot de passe ou une image altérée est détecté, au lieu de produire un texte incohérent.
- Sans `-p` sur une image chiffrée, le programme indique qu'un mot de passe est nécessaire.

### 2. Répartition pseudo-aléatoire des bits

Avec `-p`, les bits du message ne sont pas écrits à la suite. Ils sont dispersés dans toute l'image, à des positions tirées d'un générateur initialisé avec une graine dérivée du mot de passe. Sans le mot de passe, on ne sait pas quelles composantes lire, et la modification n'est plus concentrée en haut de l'image, ce qui la rend plus difficile à repérer par stéganalyse.

### 3. Commande `capacity`

```
$ stegano capacity input/paysage.png
input/paysage.png: 800x500 px, 1200000 usable bits
  max secret length: 149991 bytes
  max secret length with -p: 149947 bytes
```

### 4. Gestion des erreurs

Le programme affiche un message clair et retourne un code de sortie `1` dans ces cas :

- fichier introuvable ou illisible ;
- sortie dans un format autre que `.png` (un format avec perte comme le JPEG détruirait les données) ;
- image ne contenant aucun message ;
- mot de passe manquant ou incorrect.

### 5. Tests automatiques

```bash
python -m unittest discover -s src/tests -v
```

Les tests couvrent :

- l'aller-retour ASCII, Unicode et avec un secret vide ;
- les images RGBA (alpha intact), en palette et en niveaux de gris ;
- la capacité exacte ;
- le fait que seules les composantes ±1 sont modifiées ;
- le chiffrement (mot de passe manquant ou faux) ;
- les messages de la CLI.

## Arborescence

```
stegano/
├── input/                 images originales
├── output/                images contenant un secret
├── src/
│   ├── main.py            lanceur sans installation
│   ├── pyproject.toml     installation (pip install ./src) -> commande `stegano`
│   ├── requirements.txt
│   ├── steglsb/
│   │   ├── cli.py         interface en ligne de commande (argparse)
│   │   ├── stego.py       format des données, hide() / reveal()
│   │   ├── lsb.py         écriture / lecture des bits de poids faible
│   │   ├── image.py       chargement / conversion / sauvegarde PNG
│   │   ├── crypto.py      bonus : AES-256-GCM + PBKDF2
│   │   └── errors.py
│   └── tests/
│       └── test_stegano.py
└── README.md
```
