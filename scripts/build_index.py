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
                "room_type": fm.get("type") or "-",
                "duration_minutes": fm.get("duration_minutes") or "",
                "points": fm.get("points") or None,
                "completed_at": fm.get("completed_at") or "",
                "status": fm.get("status") or "",
                "url": fm.get("url") or "",
                "path": md.relative_to(ROOMS_DIR).as_posix(),
            }
        )
    return rooms


def _fmt_duration(minutes):
    try:
        m = int(minutes)
    except (TypeError, ValueError):
        return "-"
    if m >= 60 and m % 60 == 0:
        return f"{m // 60}h"
    if m >= 60:
        return f"{m // 60}h{m % 60:02d}"
    return f"{m}min"


def build_index(username=None):
    rooms = collect_rooms()
    rooms.sort(key=lambda r: (str(r["difficulty"]).lower(), str(r["room_type"]).lower(), str(r["name"]).lower()))

    lines = [
        "# Rooms Concluídas",
        "",
        f"Total: **{len(rooms)}** rooms",
        "",
        "## Estatísticas",
        "",
    ]

    by_diff, by_type, by_cat = {}, {}, {}
    total_minutes = 0
    for r in rooms:
        by_diff[r["difficulty"]] = by_diff.get(r["difficulty"], 0) + 1
        by_type[r["room_type"]] = by_type.get(r["room_type"], 0) + 1
        by_cat[r["category"]] = by_cat.get(r["category"], 0) + 1
        try:
            total_minutes += int(r["duration_minutes"] or 0)
        except (TypeError, ValueError):
            pass

    lines.append("**Por dificuldade:** " + ", ".join(
        f"{k}: {v}" for k, v in sorted(by_diff.items(), key=lambda x: -x[1])
    ))
    lines.append("**Por modalidade:** " + ", ".join(
        f"{k}: {v}" for k, v in sorted(by_type.items(), key=lambda x: -x[1])
    ))
    lines.append("**Tempo estimado total:** " + _fmt_duration(total_minutes))
    lines += [
        "",
        "**Top categorias:** " + ", ".join(
            f"{k} ({v})" for k, v in sorted(by_cat.items(), key=lambda x: -x[1])[:10]
        ),
        "",
        "## Índice",
        "",
        "| Room | Dificuldade | Tipo | Categoria | Duração | Arquivo | Link |",
        "|---|---|---|---|---:|---|---|",
    ]
    for r in rooms:
        pts = r["points"] if r["points"] else "-"
        dur = _fmt_duration(r["duration_minutes"])
        name = str(r["name"]).replace("|", "\\|")
        link = f"[{r['path'].split('/')[-1]}]({r['path']})"
        thm = f"[THM]({r['url']})" if r["url"] else "-"
        lines.append(
            f"| {name} | {r['difficulty']} | {r['room_type']} | {r['category']} | "
            f"{dur} | {link} | {thm} |"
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
