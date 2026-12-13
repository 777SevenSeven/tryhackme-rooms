#!/usr/bin/env python3
"""
Sincroniza as rooms concluídas do TryHackMe para este repositório.

Uso:
    python scripts/sync_rooms.py [--user-id ID] [--dry-run] [--no-readme]

A lista de rooms concluídas é obtida do endpoint público de perfil:
    GET https://tryhackme.com/api/v2/public-profile/completed-rooms
        ?user=<USER_ID>&limit=<N>&page=<N>

O `user_id` é o hash público do perfil (visível na URL de rede ao abrir
seu perfil no navegador). Configure em config.json ou passe via --user-id
ou variável de ambiente THM_USER_ID.

Observações:
- O endpoint é não-oficial e pode estar atrás de um checkpoint da Vercel
  (HTTP 429 ou página HTML de verificação). Nesse caso o script tenta
  novamente com backoff e, se persistir, aborta com instruções.
- Arquivos de room já existentes têm o corpo (suas notas) preservado;
  apenas o frontmatter é atualizado.
"""

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_index import build_index  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.json"
DATA_PATH = ROOT / "data" / "rooms.json"
ROOMS_DIR = ROOT / "rooms"
TEMPLATE_PATH = ROOT / "templates" / "room-template.md"

API_URL = "https://tryhackme.com/api/v2/public-profile/completed-rooms"
BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
MAX_RETRIES = 4
BACKOFF_BASE = 5  # segundos; dobra a cada tentativa


# ---------------------------------------------------------------- config

def load_config():
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return {}


def resolve_user_id(cli_value):
    cfg = load_config()
    value = (
        cli_value
        or os.environ.get("THM_USER_ID")
        or cfg.get("user_id")
        or cfg.get("username")
    )
    if not value:
        sys.exit(
            "User ID não configurado.\n"
            "1. Abra https://tryhackme.com/p/andreQueiroz no navegador\n"
            "2. Abra as ferramentas de desenvolvedor (F12) > aba Rede\n"
            "3. Procure a requisição 'completed-rooms' e copie o valor do "
            "parâmetro 'user' da URL\n"
            "4. Coloque em config.json (campo user_id) ou passe --user-id"
        )
    return value


def profile_params(user_id):
    """O endpoint aceita `user=<hash público>`; algumas versões/documentação
    indicam `username`. Se o valor parecer um hash de 24 hex, usa `user`."""
    if re.fullmatch(r"[0-9a-fA-F]{24}", str(user_id)):
        return {"user": user_id}
    return {"username": user_id}


# ---------------------------------------------------------------- fetch

def fetch_page(session, params, page, limit):
    params = {**params, "limit": limit, "page": page}
    resp = session.get(API_URL, params=params, timeout=30)

    if resp.status_code == 429:
        raise CheckpointError("HTTP 429 (rate limit / checkpoint da Vercel)")
    if resp.status_code != 200:
        raise CheckpointError(f"HTTP {resp.status_code}")
    if not resp.text.lstrip().startswith(("{", "[")):
        raise CheckpointError("resposta HTML (checkpoint de verificação)")
    try:
        return resp.json()
    except json.JSONDecodeError:
        raise CheckpointError("resposta não é JSON válido")


class CheckpointError(Exception):
    pass


def fetch_all_rooms(user_id, page_limit, delay):
    params = profile_params(user_id)
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": BROWSER_UA,
            "Accept": "application/json",
            "Referer": "https://tryhackme.com/",
        }
    )

    rooms, page = [], 1
    while True:
        attempt = 0
        while True:
            try:
                payload = fetch_page(session, params, page, page_limit)
                break
            except CheckpointError as exc:
                attempt += 1
                if attempt > MAX_RETRIES:
                    sys.exit(
                        f"API bloqueada após {MAX_RETRIES} tentativas: {exc}\n"
                        "O TryHackMe pode estar exigindo verificação de "
                        "navegador. Aguarde alguns minutos e rode de novo, "
                        "ou execute o script a partir do seu navegador "
                        "(DevTools > Console) usando o mesmo endpoint."
                    )
                wait = BACKOFF_BASE * (2 ** (attempt - 1))
                print(f"  página {page}: {exc} — tentando em {wait}s...")
                time.sleep(wait)

        data = payload.get("data") or {}
        docs = data.get("docs") or []
        if not docs:
            break
        rooms.extend(docs)
        print(f"  página {page}: +{len(docs)} rooms (total {len(rooms)})")

        # Paginação observada: hasNextPage/nextPage, com fallback para totalPages
        if data.get("hasNextPage") is False:
            break
        if data.get("hasNextPage"):
            page = data.get("nextPage") or page + 1
        else:
            total_pages = data.get("totalPages")
            if total_pages and page >= total_pages:
                break
            if len(docs) < page_limit:
                break
            page += 1
        time.sleep(delay)

    return rooms


# ------------------------------------------------------------- normalize

def first_key(obj, *names):
    for name in names:
        if obj.get(name) not in (None, ""):
            return obj[name]
    return None


def slugify(text):
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", str(text).lower()).strip("-")
    return slug or "sem-nome"


def normalize_room(doc):
    code = first_key(doc, "code", "path_code", "room_code", "slug")
    title = first_key(doc, "title", "name", "room_name") or code or "Sem título"
    room_type = first_key(doc, "type", "kind")
    category = (
        first_key(doc, "category", "category_name", "tag")
        or (room_type.title() if room_type else None)
        or "Outros"
    )
    difficulty = first_key(doc, "difficulty", "level", "difficulty_level") or "N/A"
    points = first_key(doc, "points", "score", "max_points")
    time_to_complete = first_key(doc, "timeToComplete", "time_to_complete")
    free_to_use = first_key(doc, "freeToUse", "free_to_use")
    completed_at = first_key(
        doc, "completed_at", "completedAt", "completed", "created_at", "date"
    )
    url = first_key(doc, "url", "link") or (
        f"https://tryhackme.com/room/{code}" if code else ""
    )
    return {
        "code": code,
        "title": title,
        "category": category,
        "difficulty": difficulty,
        "points": points,
        "time_to_complete": time_to_complete,
        "free_to_use": free_to_use,
        "type": room_type,
        "completed_at": completed_at,
        "url": url,
    }


# ------------------------------------------------------------------ files

def split_frontmatter(text):
    """Retorna (dict-ish raw frontmatter str, body). Aceita YAML simples."""
    if not text.startswith("---"):
        return None, text
    end = text.find("\n---", 3)
    if end == -1:
        return None, text
    fm = text[3:end].strip("\n")
    body = text[end + 4 :].lstrip("\n")
    return fm, body


def build_frontmatter(room):
    lines = [
        "---",
        f'name: "{room["title"]}"',
        "platform: TryHackMe",
        f'category: "{room["category"]}"',
        f'difficulty: "{room["difficulty"]}"',
        "status: completed",
    ]
    if room["points"] is not None:
        lines.append(f'points: {room["points"]}')
    if room["completed_at"]:
        lines.append(f'completed_at: "{room["completed_at"]}"')
    lines.append(f'url: "{room["url"]}"')
    lines.append(f'code: "{room["code"]}"')
    lines.append("---")
    return "\n".join(lines)


def default_body(room):
    """Renderiza templates/room-template.md; fallback para corpo simples."""
    if TEMPLATE_PATH.exists():
        body = TEMPLATE_PATH.read_text(encoding="utf-8")
        # Remove o frontmatter do template — o nosso é gerado por build_frontmatter
        end = body.find("\n---", 3)
        if body.startswith("---") and end != -1:
            body = body[end + 4 :].lstrip("\n")
        today = datetime.now(timezone.utc).date().isoformat()
        for needle, value in (
            ("ROOM_NAME", room["title"]),
            ("ROOM_SLUG", room["code"] or slugify(room["title"])),
            ("CATEGORY", room["category"]),
            ("DIFFICULTY", room["difficulty"]),
            ("DATE_COMPLETED", today),
            ("TARGET_OS", "-"),
        ):
            body = body.replace(needle, str(value))
        return body.strip()

    return (
        f"# {room['title']}\n\n"
        f"- **Room:** {room['url']}\n"
        f"- **Categoria:** {room['category']}\n"
        f"- **Dificuldade:** {room['difficulty']}\n\n"
        "## Notas\n\n"
        "<!-- Escreva aqui suas notas, comandos importantes e aprendizados. -->\n\n"
        "## Flags / Respostas\n\n"
        "<!-- Opcional: registre flags encontradas. Não publique conteúdo "
        "protegido da plataforma. -->\n"
    )


def write_room_file(room, dry_run):
    cat_dir = slugify(room["category"])
    fname = f"{slugify(room['title'])}-{slugify(room['code'] or '')}.md"
    fname = fname.strip("-") + ".md" if not fname.endswith(".md") else fname
    path = ROOMS_DIR / cat_dir / fname

    body = None
    if path.exists():
        _, body = split_frontmatter(path.read_text(encoding="utf-8"))
    body = body if body else default_body(room)

    content = build_frontmatter(room) + "\n\n" + body.strip() + "\n"

    if dry_run:
        print(f"  [dry-run] {path.relative_to(ROOT)}")
        return

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_data_json(rooms, dry_run):
    payload = {
        "synced_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "count": len(rooms),
        "rooms": rooms,
    }
    if dry_run:
        print("  [dry-run] data/rooms.json")
        return
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def write_index(dry_run):
    if dry_run:
        print("  [dry-run] rooms/README.md (build_index)")
        return
    n = build_index()
    print(f"  índice rooms/README.md: {n} rooms")


# ------------------------------------------------------------------ main

def main():
    parser = argparse.ArgumentParser(description="Sync THM completed rooms")
    parser.add_argument(
        "--user-id",
        help="hash público do perfil THM ou username (ex.: andreQueiroz)",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--no-readme", action="store_true")
    args = parser.parse_args()

    cfg = load_config()
    user_id = resolve_user_id(args.user_id)
    page_limit = int(cfg.get("page_limit", 30))
    delay = float(cfg.get("request_delay_seconds", 2))

    print(f"Buscando rooms concluídas (user_id={user_id})...")
    docs = fetch_all_rooms(user_id, page_limit, delay)
    rooms = [normalize_room(d) for d in docs]
    print(f"{len(rooms)} rooms encontradas.")

    for room in rooms:
        write_room_file(room, args.dry_run)
    write_data_json(rooms, args.dry_run)
    if not args.no_readme:
        write_index(args.dry_run)

    print("Sincronização concluída." + (" (dry-run)" if args.dry_run else ""))


if __name__ == "__main__":
    main()
