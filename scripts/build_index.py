#!/usr/bin/env python3
"""Gera rooms/README.md escaneando o frontmatter dos arquivos em rooms/.

Não depende da API do TryHackMe — funciona offline. Chamado por
sync_rooms.py e new_room.py, mas pode rodar sozinho:

    python scripts/build_index.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROOMS_DIR = ROOT / "rooms"
INDEX_PATH = ROOMS_DIR / "README.md"


def parse_frontmatter(path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    data = {}
    for line in text[3:end].splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, _, value = line.partition(":")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            data[key] = [p.strip() for p in inner.split(",") if p.strip()]
        else:
            data[key] = value
    return data


def collect_rooms():
    rooms = []
    for md in sorted(ROOMS_DIR.rglob("*.md")):
        if md == INDEX_PATH:
            continue
        fm = parse_frontmatter(md)
        if not fm:
            continue
        rooms.append(
            {
                "name": fm.get("name") or md.stem,
                "category": fm.get("category") or "Outros",
                "difficulty": fm.get("difficulty") or "N/A",
                "points": fm.get("points") or None,
                "completed_at": fm.get("completed_at") or "",
                "status": fm.get("status") or "",
                "url": fm.get("url") or "",
                "path": md.relative_to(ROOMS_DIR).as_posix(),
            }
        )
    return rooms


def build_index(username=None):
    rooms = collect_rooms()
    rooms.sort(key=lambda r: (str(r["category"]).lower(), str(r["name"]).lower()))

    lines = [
        "# Rooms Concluídas",
        "",
        f"Total: **{len(rooms)}** rooms",
        "",
        "| Room | Categoria | Dificuldade | Pontos | Concluída em | Arquivo | Link |",
        "|---|---|---|---:|---|---|---|",
    ]
    for r in rooms:
        pts = r["points"] if r["points"] else "-"
        done = r["completed_at"] or "-"
        name = str(r["name"]).replace("|", "\\|")
        link = f"[{r['path'].split('/')[-1]}]({r['path']})"
        thm = f"[THM]({r['url']})" if r["url"] else "-"
        lines.append(
            f"| {name} | {r['category']} | {r['difficulty']} | {pts} | "
            f"{done} | {link} | {thm} |"
        )
    lines += [
        "",
        "---",
        "",
        "_Índice gerado por `scripts/build_index.py` — não edite manualmente._",
    ]
    INDEX_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(rooms)


if __name__ == "__main__":
    n = build_index()
    print(f"Índice gerado: {n} rooms em {INDEX_PATH.relative_to(ROOT)}")
    sys.exit(0)
