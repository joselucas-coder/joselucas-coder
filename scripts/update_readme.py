import json
import os
import re
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

USERNAME = os.getenv("GITHUB_REPOSITORY_OWNER", "joselucas-coder")
TOKEN = os.getenv("GITHUB_TOKEN")
README_PATH = Path("README.md")

START_MARKER = "<!-- PROJECTS:START -->"
END_MARKER = "<!-- PROJECTS:END -->"
BRT = timezone(timedelta(hours=-3))


def fetch_public_repos(username: str) -> list[dict]:
    url = f"https://api.github.com/users/{username}/repos?type=owner&sort=pushed&per_page=100"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{username}-profile-updater",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as response:
        repos = json.loads(response.read().decode("utf-8"))

    filtered = [
        repo
        for repo in repos
        if not repo.get("private")
        and not repo.get("archived")
        and repo["name"].lower() != username.lower()
    ]
    filtered.sort(key=lambda r: r.get("pushed_at") or "", reverse=True)
    return filtered


def escape_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ").strip()


def format_topics(repo: dict) -> str:
    topics = repo.get("topics") or []
    tags = [f"`{t}`" for t in topics[:4]]
    if not tags and repo.get("language"):
        tags = [f"`{repo['language']}`"]
    return " ".join(tags) if tags else "—"


def format_date(iso_str: str | None) -> str:
    if not iso_str:
        return "—"
    dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00")).astimezone(BRT)
    return dt.strftime("%d/%m/%Y")


def build_table(repos: list[dict]) -> str:
    if not repos:
        return "_Nenhum repositório público encontrado._"

    lines = [
        "| Projeto | Descrição | Stack / Tópicos | Atualizado |",
        "| :--- | :--- | :--- | :---: |",
    ]

    for repo in repos:
        name = repo["name"]
        url = repo["html_url"]
        desc = escape_cell(repo.get("description") or "Sem descrição cadastrada.")
        stack = format_topics(repo)
        updated = format_date(repo.get("pushed_at"))
        lines.append(f"| **[{name}]({url})** | {desc} | {stack} | {updated} |")

    now_brt = datetime.now(BRT).strftime("%d/%m/%Y às %H:%M")
    lines.append("")
    lines.append(
        f"<sub>Sincronizado automaticamente em {now_brt} (BRT) via Python + GitHub REST API.</sub>"
    )
    return "\n".join(lines)


def update_readme(new_section: str) -> bool:
    content = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"({re.escape(START_MARKER)}).*?({re.escape(END_MARKER)})",
        flags=re.DOTALL,
    )

    if not pattern.search(content):
        raise ValueError("Marcadores PROJECTS:START / PROJECTS:END não encontrados no README.md.")

    updated = pattern.sub(
        lambda m: f"{m.group(1)}\n{new_section}\n{m.group(2)}",
        content,
        count=1,
    )

    if updated == content:
        return False

    README_PATH.write_text(updated, encoding="utf-8")
    return True


def main() -> None:
    repos = fetch_public_repos(USERNAME)
    table = build_table(repos)
    changed = update_readme(table)
    print("README.md atualizado." if changed else "Nenhuma alteração necessária.")


if __name__ == "__main__":
    main()
