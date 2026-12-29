import json
import os
import re
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone

USERNAME = os.environ.get("GITHUB_USERNAME", "Anbarasu2410")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README_PATH = "Readme.md"

HIGHLIGHTED_ACTIVE_REPOS = [
    "rust-lang/rust",
    "argoproj/argo-cd",
    "cocotb/cocotb",
    "ankidroid/Anki-Android",
    "joomla/joomla-cms",
    "llvm/llvm-project",
]


def github_get(url: str) -> dict:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-readme-updater",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_all_prs(query: str) -> tuple[int, list[dict]]:
    items: list[dict] = []
    total_count = 0
    page = 1
    while True:
        encoded = urllib.parse.quote(query, safe="")
        url = f"https://api.github.com/search/issues?q={encoded}&per_page=100&page={page}"
        data = github_get(url)
        total_count = data.get("total_count", 0)
        batch = data.get("items", [])
        if not batch:
            break
        items.extend(batch)
        if len(items) >= total_count or page >= 10:
            break
        page += 1
    return total_count, items


def replace_block(content: str, marker: str, replacement: str) -> str:
    start = f"<!-- AUTO:{marker}:START -->"
    end = f"<!-- AUTO:{marker}:END -->"
    pattern = re.compile(
        re.escape(start) + r".*?" + re.escape(end),
        re.DOTALL,
    )
    new_block = f"{start}\n{replacement}\n{end}"
    if not pattern.search(content):
        raise ValueError(f"Marker block not found in {README_PATH}: {marker}")
    return pattern.sub(lambda _: new_block, content, count=1)


def strip_timestamp(text: str) -> str:
    return re.sub(r"\*Last synced:.*?\*", "*Last synced: <TS>*", text)


def build_stats() -> dict:
    total_prs, all_items = fetch_all_prs(f"is:pr author:{USERNAME} -user:{USERNAME}")
    merged_prs, merged_items = fetch_all_prs(f"is:pr author:{USERNAME} is:merged -user:{USERNAME}")

    all_counts = Counter()
    for item in all_items:
        repo = item["repository_url"].split("/repos/")[-1]
        all_counts[repo] += 1

    merged_counts = Counter()
    for item in merged_items:
        repo = item["repository_url"].split("/repos/")[-1]
        merged_counts[repo] += 1

    total_repos = len(all_counts)
    merged_repos_sorted = sorted(
        merged_counts.items(),
        key=lambda kv: (-kv[1], -all_counts.get(kv[0], 0), kv[0].lower()),
    )

    return {
        "total_prs": total_prs,
        "merged_prs": merged_prs,
        "total_repos": total_repos,
        "merged_repo_count": len(merged_repos_sorted),
        "merged_repos": merged_repos_sorted,
        "all_counts": all_counts,
    }


def render_typing_svg(stats: dict) -> str:
    m = stats["merged_prs"]
    return (
        f'<a href="https://github.com/{USERNAME}">\n'
        f'  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1000&color=00C6FF&center=true&vCenter=true&width=760&lines=Full+Stack+%26+Backend+Developer+%F0%9F%9A%80;{m}%2B+Merged+Open-Source+PRs+%F0%9F%8C%8D;Node.js+%7C+FastAPI+%7C+Next.js+%7C+GenAI;Published+VS+Code+Extension+Author+%F0%9F%9B%A0%EF%B8%8F" alt="Typing SVG" />\n'
        f"</a>"
    )


def render_about_yaml(stats: dict) -> str:
    return (
        "```yaml\n"
        "name:         Anbarasu S\n"
        "role:         Full Stack & Backend Developer\n"
        "location:     Madurai, Tamil Nadu, India\n"
        "company:      Spiritminetech\n"
        f"open_source:  {stats['total_prs']} External PRs • {stats['merged_prs']} Merged PRs across {stats['merged_repo_count']} Repos\n"
        "published:    VS Code Extension (BreakPoint) on Marketplace ✅\n"
        "```"
    )


def render_about_bullet(stats: dict) -> str:
    repo_list = ", ".join(f"`{repo}`" for repo, _ in stats["merged_repos"][:5])
    extra = stats["merged_repo_count"] - 5
    suffix = f", and {extra} more" if extra > 0 else ""
    return (
        f"- 🌍 Active **open-source contributor** — **{stats['merged_prs']} merged PRs** "
        f"across {repo_list}{suffix}"
    )


def render_oss_section(stats: dict, timestamp: str) -> str:
    badges = (
        '<div align="center">\n\n'
        f'![External PRs](https://img.shields.io/badge/External_PRs-{stats["total_prs"]}-2575FC?style=for-the-badge&logo=github&logoColor=white)\n'
        f'![Merged PRs](https://img.shields.io/badge/Merged_PRs-{stats["merged_prs"]}-00C853?style=for-the-badge&logo=git&logoColor=white)\n'
        f'![Merged Repos](https://img.shields.io/badge/Merged_Repos-{stats["merged_repo_count"]}-00A8E8?style=for-the-badge&logo=checkmarx&logoColor=white)\n'
        f'![Total Repos](https://img.shields.io/badge/Total_Repos-{stats["total_repos"]}-6A11CB?style=for-the-badge&logo=opensourceinitiative&logoColor=white)\n\n'
        "</div>"
    )

    rows = []
    for repo, merged in stats["merged_repos"]:
        total = stats["all_counts"].get(repo, merged)
        merged_url = f"https://github.com/{repo}/pulls?q=is%3Apr+author%3A{USERNAME}+is%3Amerged"
        all_url = f"https://github.com/{repo}/pulls?q=is%3Apr+author%3A{USERNAME}"
        rows.append(
            f"| **[{repo}](https://github.com/{repo})** | **{merged}** | {total} | ✅ Merged | "
            f"[View Merged]({merged_url}) · [All PRs]({all_url}) |"
        )

    table = (
        "### ✅ Merged Contributions\n\n"
        "| Repository | Merged PRs | Total PRs | Status | Links |\n"
        "| :--- | :---: | :---: | :---: | :--- |\n"
        + "\n".join(rows)
    )

    merged_set = {repo for repo, _ in stats["merged_repos"]}
    active_parts = []
    for repo in HIGHLIGHTED_ACTIVE_REPOS:
        if repo in merged_set:
            continue
        count = stats["all_counts"].get(repo, 0)
        if count > 0:
            label = f" ({count} PR{'s' if count != 1 else ''})"
            active_parts.append(
                f"[`{repo}`](https://github.com/{repo}/pulls?q=is%3Apr+author%3A{USERNAME}){label}"
            )

    active_line = ""
    if active_parts:
        active_line = "\n\n> **Other active contributions:** " + " · ".join(active_parts)

    footer = (
        f"\n\n<sub>*Last synced: {timestamp} · Auto-updated every 6 hours via GitHub Actions*</sub>"
    )

    return f"{badges}\n\n{table}{active_line}{footer}"


def main() -> None:
    stats = build_stats()
    with open(README_PATH, "r", encoding="utf-8") as f:
        original = f.read()

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    updated = original
    updated = replace_block(updated, "TYPING_SVG", render_typing_svg(stats))
    updated = replace_block(updated, "ABOUT_YAML", render_about_yaml(stats))
    updated = replace_block(updated, "ABOUT_BULLET", render_about_bullet(stats))
    updated = replace_block(updated, "OSS_SECTION", render_oss_section(stats, timestamp))

    if strip_timestamp(updated) == strip_timestamp(original):
        print("No stat changes detected; skipping README write.")
        return

    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(updated)
    print(
        f"Updated {README_PATH}: "
        f"{stats['merged_prs']} merged / {stats['total_prs']} external PRs "
        f"across {stats['total_repos']} repos."
    )


if __name__ == "__main__":
    main()
