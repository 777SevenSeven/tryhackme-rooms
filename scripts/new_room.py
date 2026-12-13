#!/usr/bin/env python3
"""Cria o arquivo de uma room a partir do template, sem precisar da API.

Uso:
    python scripts/new_room.py "Linux Fundamentals Part 1" \
        -c linux -d Easy --slug linuxfundamentalspart1

Depois de escrever o arquivo, regenera rooms/README.md.
"""

import argparse
import datetime
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_index import build_index  # noqa: E402

TEMPLATE = ROOT / "templates" / "room-template.md"
ROOMS_DIR = ROOT / "rooms"


def slugify(text):
    import re

    slug = re.sub(r"[^a-zA-Z0-9]+", "-", str(text).lower()).strip("-")
    return slug or "room"


def main():
    p = argparse.ArgumentParser(description="Scaffold de writeup de room THM")
    p.add_argument("room", help="Nome da room como aparece no TryHackMe")
    p.add_argument("-c", "--category", default="misc", help="Categoria/tema (metadado)")
    p.add_argument("-d", "--difficulty", default="Easy")
    p.add_argument("-t", "--type", default="walkthrough",
                   choices=["walkthrough", "challenge", "other"],
                   help="Modalidade da room (define a pasta)")
    p.add_argument("--os", dest="target_os", default="")
    p.add_argument("--slug", help="Slug da room na URL (default: derivado do nome)")
    p.add_argument("--force", action="store_true", help="Sobrescrever se existir")
    args = p.parse_args()

    slug = args.slug or slugify(args.room)
    diff = args.difficulty if args.difficulty.isalpha() else "unclassified"
    dest_dir = ROOMS_DIR / slugify(diff) / slugify(args.type)
    dest = dest_dir / f"{slugify(args.room)}-{slug}.md"

    if dest.exists() and not args.force:
        sys.exit(f"Já existe: {dest.relative_to(ROOT)} (use --force)")

    if not TEMPLATE.exists():
        sys.exit(f"Template não encontrado: {TEMPLATE}")

    body = TEMPLATE.read_text(encoding="utf-8")
    today = datetime.date.today().isoformat()
    for needle, value in (
        ("ROOM_NAME", args.room),
        ("ROOM_SLUG", slug),
        ("CATEGORY", args.category),
        ("DIFFICULTY", args.difficulty),
        ("TYPE", args.type),
        ("DATE_COMPLETED", today),
        ("TARGET_OS", args.target_os or "-"),
    ):
        body = body.replace(needle, value)

    dest_dir.mkdir(parents=True, exist_ok=True)
    dest.write_text(body, encoding="utf-8")
    print(f"Criado: {dest.relative_to(ROOT)}")

    build_index()
    print("Índice rooms/README.md atualizado.")


if __name__ == "__main__":
    main()
