# tryhackme-rooms

Repositório pessoal que registra as rooms do **TryHackMe** que eu concluo.
Inspirado no fluxo do Beecrowd Downloader: um script busca as rooms
concluídas no perfil público do THM e gera um arquivo Markdown por room,
mais um índice e um `rooms.json`.

## Estrutura

```
tryhackme-rooms/
├── README.md              # esta documentação
├── config.json            # user_id público do perfil THM
├── requirements.txt
├── data/
│   └── rooms.json         # dump JSON de todas as rooms sincronizadas
├── rooms/
│   ├── README.md          # índice + estatísticas gerados
│   └── <dificuldade>/     # easy/ info/ medium/ hard/ insane/ unclassified/
│       └── <modalidade>/  # walkthrough/ challenge/ other/
│           └── *.md       # um arquivo por room concluída
├── templates/
│   └── room-template.md   # template de writeup (recon -> foothold -> privesc)
└── scripts/
    ├── sync_rooms.py      # sincronização com a API pública do THM
    ├── new_room.py        # cria arquivo de room manualmente (sem API)
    └── build_index.py     # regenera rooms/README.md a partir do frontmatter
```

## Como atualizar

1. Instale a dependência:

   ```bash
   pip install -r requirements.txt
   ```

2. Configure seu `user_id` em `config.json` (ou passe `--user-id` /
   variável de ambiente `THM_USER_ID`).

   Para descobrir o `user_id`:
   - Abra `https://tryhackme.com/p/<seu-username>` no navegador
   - DevTools (F12) → aba **Rede**
   - Procure a requisição `completed-rooms` e copie o valor do parâmetro
     `user` da URL (é um hash público, ex.: `659d12cf86b9ed139d4d1753`)

3. Rode a sincronização:

   ```bash
   python scripts/sync_rooms.py
   ```

   Opções: `--dry-run` (só mostra o que faria) e `--no-readme` (não
   regenera o índice).

## Adicionar uma room manualmente

Se a API estiver bloqueada ou você quiser criar a room antes do sync:

```bash
python scripts/new_room.py "Nome da Room" -d Easy -t walkthrough -c linux --slug slug-da-room
```

Isso cria `rooms/<categoria>/<nome>-<slug>.md` a partir do template e
atualiza o índice. O `sync_rooms.py` depois só preenche o frontmatter —
suas notas nunca são sobrescritas.

Para regenerar só o índice (offline):

```bash
python scripts/build_index.py
```

## Notas

- O endpoint usado (`/api/v2/public-profile/completed-rooms`) é
  **não-oficial** e pode exigir verificação de navegador (checkpoint da
  Vercel / HTTP 429). O script faz backoff automático; se persistir,
  aguarde e rode novamente.
- O script **preserva o corpo** dos arquivos de room já existentes —
  você pode escrever suas notas em cada `.md` que elas não serão
  sobrescritas na próxima sincronização (apenas o frontmatter é
  atualizado).
- Não armazene cookies de sessão (`Connect.sid`) neste repositório.
