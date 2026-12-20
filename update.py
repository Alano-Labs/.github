"""Generate the public organization profile using GitHub CLI."""
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

QUERY = ("is:pr author:Alano-ai is:public -user:Alano-ai "
         "-org:ocean-lab-fjcpc -org:ProjectArenaLab -org:Alano-Labs")


def fetch():
    seen = set()
    for page in range(1, 11):
        raw = subprocess.check_output([
            "gh", "api", "-X", "GET", "search/issues", "-f", "q=" + QUERY,
            "-f", "per_page=100", "-f", f"page={page}", "-f", "sort=created",
        ])
        result = json.loads(raw)
        if result["incomplete_results"] or not result["total_count"]:
            raise RuntimeError("Incomplete or empty search")
        for pr in result["items"]:
            url = pr["html_url"]
            match = re.fullmatch(r"https://github.com/([\w.-]+/[\w.-]+)/pull/(\d+)", url)
            if not match or pr["user"]["id"] != 119793584 or url in seen:
                raise ValueError("Unexpected search result")
            seen.add(url)
            state = "merged" if pr["pull_request"]["merged_at"] else pr["state"]
            yield match[1], state, f"[#{match[2]}]({url})"
        if len(seen) == result["total_count"]:
            return
    raise RuntimeError("Search exceeded GitHub's 1000-result limit")


def render(records):
    projects = defaultdict(lambda: {"merged": [], "open": [], "closed": []})
    for repo, state, link in records:
        projects[repo][state].append(link)
    merged, opened, closed = [
        sum(len(p[key]) for p in projects.values()) for key in ("merged", "open", "closed")
    ]
    lines = [
        "# Alano-Labs", "",
        "这里收录 [Alano-ai](https://github.com/Alano-ai) 参与的开源项目。"
        "组织内的 Fork 用于开发和验证，点击项目名可访问上游仓库。", "",
        "## 已合并的改进", "",
        "- [Horizon · Windows 测试兼容性](https://github.com/horizon-rust/horizon/pull/24928)"
        " · 统一使用 UTF-8 读写测试文件，并在 Windows 上通过 Bash 执行测试脚本。",
        "- [GitHub 中文化 · 成就页面](https://github.com/maboloshi/github-chinese/pull/887)"
        " · 修正成就历史记录中的中文翻译。", "",
        "## 公开协作记录", "",
        f"**{len(projects)}** 个上游项目 · **{merged+opened+closed}** 个 PR · "
        f"**{merged}** 已合并 · **{opened}** 进行中 · **{closed}** 已关闭未合并", "",
        "| 上游项目 | 已合并 | 进行中 | 已关闭未合并 |", "|---|---|---|---|",
    ]
    for repo, groups in sorted(projects.items(), key=lambda pair: pair[0].lower()):
        cells = [" ".join(links) or "—" for links in groups.values()]
        lines.append(f"| [{repo}](https://github.com/{repo}) | " + " | ".join(cells) + " |")
    lines.extend(["", "每日按 GitHub 公开 PR 更新，包含迁入组织前的贡献。"
                  "[查看统计范围](https://github.com/Alano-Labs/.github/blob/main/update.py)", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    Path("profile/README.md").write_bytes(render(fetch()).encode("utf-8"))
