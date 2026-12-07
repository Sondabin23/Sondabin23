import argparse
import json
from html import escape
from pathlib import Path
from urllib.parse import quote

START = "<!-- BEGIN PROJECT DIRECTORY -->"
END = "<!-- END PROJECT DIRECTORY -->"


def public_projects(pages, owner):
    username = owner.casefold()
    projects = {}
    for page in pages:
        for repo in page:
            name = repo["name"]
            repo_owner = repo["owner"]["login"]
            if (
                repo["private"]
                or repo.get("visibility", "public") != "public"
                or repo_owner.casefold() != username
                or name.casefold() == username
            ):
                continue
            projects[name] = " ".join((repo.get("description") or "").split())
    return sorted(projects.items(), key=lambda project: project[0].casefold())


def render_rows(projects, owner):
    rows = ["<table>"]
    for name, description in projects:
        link = f"https://github.com/{quote(owner, safe='')}/{quote(name, safe='')}"
        label = escape(name)
        details = f"<br><sub>{escape(description)}</sub>" if description else ""
        rows.extend([
            "  <tr>",
            '    <td valign="top"><code>&lt;DIR&gt;</code></td>',
            f'    <td><a href="{link}"><code>{label}</code></a>{details}</td>',
            f'    <td valign="top"><a href="{link}">OPEN REPO</a></td>',
            "  </tr>",
        ])
    if not projects:
        rows.append("  <tr><td>표시할 공개 저장소가 없습니다.</td></tr>")
    rows.append("</table>")
    return "\n".join(rows)


def update_readme(source, directory):
    if source.count(START) != 1 or source.count(END) != 1:
        raise ValueError("README must contain one set of project directory markers.")
    before, remainder = source.split(START, 1)
    if END not in remainder:
        raise ValueError("Project directory markers are out of order.")
    _, after = remainder.split(END, 1)
    return f"{before}{START}\n\n{directory}\n\n{END}{after}"


def main():
    parser = argparse.ArgumentParser(description="Refresh the GitHub profile's repository directory.")
    parser.add_argument("--owner", required=True)
    parser.add_argument("--repos", required=True, type=Path)
    parser.add_argument("--readme", type=Path, default=Path("README.md"))
    args = parser.parse_args()

    pages = json.loads(args.repos.read_text(encoding="utf-8"))
    projects = public_projects(pages, args.owner)
    before = args.readme.read_text(encoding="utf-8")
    after = update_readme(before, render_rows(projects, args.owner))
    if after != before:
        args.readme.write_text(after, encoding="utf-8", newline="\n")
    print(f"{len(projects)} public project repositories.")


if __name__ == "__main__":
    main()
