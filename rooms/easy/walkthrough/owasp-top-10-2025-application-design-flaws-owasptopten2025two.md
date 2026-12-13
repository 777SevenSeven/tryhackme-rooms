---
name: "OWASP Top 10 2025: Application Design Flaws"
platform: TryHackMe
category: "Outros"
difficulty: "Easy"
type: "walkthrough"
status: completed
duration_minutes: 30
url: "https://tryhackme.com/room/owasptopten2025two"
code: "owasptopten2025two"
---

# OWASP Top 10 2025: Application Design Flaws

> Resumo de uma frase sobre o que a room ensina e como foi resolvida.
> Escreva por último, depois de terminar a room.

| | |
|---|---|
| **Room** | [OWASP Top 10 2025: Application Design Flaws](https://tryhackme.com/room/owasptopten2025two) |
| **Dificuldade** | Easy |
| **Categoria** | Walkthrough |
| **Attack path** | recon -> foothold -> privesc |

---

## 1. Recon

### Port scan

```bash
export IP=10.10.10.10
nmap -sC -sV -oN nmap/initial.txt $IP
```

| Porta | Serviço | Versão | Notas |
|---|---|---|---|
| 22/tcp | ssh | | |
| 80/tcp | http | | |

**O que chamou atenção:**
-

### Enumeração de serviços

```bash
# comandos que realmente importaram
```

Achados:
-

---

## 2. Foothold

**Vulnerabilidade:** o que é e por que existe aqui.

**Como foi encontrada:**

```bash
# o comando ou request que provou a vulnerabilidade
```

**Exploração:**

```bash
# o exploit que funcionou, exatamente como rodado
```

Shell obtido como `USUARIO`.

```bash
# estabilizar a shell
python3 -c 'import pty; pty.spawn("/bin/bash")'
```

---

## 3. Escalação de privilégio

**Enumeração:**

```bash
# linpeas / winpeas / checks manuais que acharam o caminho
```

**A fraqueza:** descreva a má configuração ou vuln em uma ou duas frases.

**Exploração:**

```bash
# a escalação
```

Root/SYSTEM obtido.

---

## 4. Flags

| Flag | Local | Valor |
|---|---|---|
| User | `/home/user/user.txt` | `REDACTED` |
| Root | `/root/root.txt` | `REDACTED` |

---

## 5. Perguntas da room

Respostas das tasks, em ordem. Curtas.

**Task 1 - Título**

1. Pergunta -> `resposta`

---

## 6. Lições aprendidas

- O que era novo aqui.
- O que custou tempo e o que acharia mais rápido.
- Qual técnica vale reutilizar na próxima máquina.

## 7. Referências

- [Título](url)
