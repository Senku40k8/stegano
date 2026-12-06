"""Interface en ligne de commande `stegano`.

    stegano hide -i <input.png> -o <output.png> -s "secret" [-p <password>]
    stegano reveal <image.png> [-p <password>]
    stegano capacity <image.png>
"""
from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from . import __version__, image, stego
from .errors import CapacityError, StegoError


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stegano",
        description="Hide and reveal secret strings in PNG images (LSB substitution).",
    )
    parser.add_argument("--version", action="version", version=f"stegano {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="<command>")
    sub.required = True

    hide = sub.add_parser("hide", help="hide a secret string in an image")
    hide.add_argument("-i", "--input", required=True, metavar="INPUT", help="original image")
    hide.add_argument("-o", "--output", required=True, metavar="OUTPUT", help="output .png image")
    hide.add_argument("-s", "--secret", required=True, metavar="SECRET", help="secret string to hide")
    hide.add_argument("-p", "--password", metavar="PASSWORD",
                      help="(bonus) encrypt the secret with AES-256-GCM and scatter it in the image")

    reveal = sub.add_parser("reveal", help="reveal the secret hidden in an image")
    reveal.add_argument("image", metavar="IMAGE", help="image containing a secret")
    reveal.add_argument("-p", "--password", metavar="PASSWORD",
                        help="(bonus) password used when hiding the secret")

    cap = sub.add_parser("capacity", help="(bonus) show how many bytes an image can hide")
    cap.add_argument("image", metavar="IMAGE", help="image to analyse")
    return parser


def _cmd_hide(args: argparse.Namespace) -> int:
    carrier = image.load(args.input)
    try:
        used = stego.hide(carrier, args.secret, args.password)
    except CapacityError:
        print("/!\\ The secret string exceeds the maximum length supported by the image.")
        return 1
    image.save(carrier, args.output)
    limit = stego.capacity(carrier, encrypted=args.password is not None)
    mode = " (encrypted)" if args.password is not None else ""
    print(f"Secret hidden in {args.output}{mode} - {used}/{limit} bytes used.")
    return 0


def _cmd_reveal(args: argparse.Namespace) -> int:
    carrier = image.load(args.image)
    secret = stego.reveal(carrier, args.password)
    print(f'secret message is: "{secret}"')
    return 0


def _cmd_capacity(args: argparse.Namespace) -> int:
    carrier = image.load(args.image)
    width, height = carrier.size
    print(f"{args.image}: {width}x{height} px, {carrier.slots} usable bits")
    print(f"  max secret length: {stego.capacity(carrier)} bytes")
    print(f"  max secret length with -p: {stego.capacity(carrier, encrypted=True)} bytes")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    # Évite un plantage à l'affichage de caractères spéciaux sur certaines consoles.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError):
            pass

    args = _build_parser().parse_args(argv)
    handlers = {"hide": _cmd_hide, "reveal": _cmd_reveal, "capacity": _cmd_capacity}
    try:
        return handlers[args.command](args)
    except StegoError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
