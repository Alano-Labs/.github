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
        '![Alano-Labs · 开源协作](https://raw.githubusercontent.com/Alano-Labs/.github/main/profile/cover.svg)',
        "",
        '<p align="center"><a href="https://github.com/Alano-ai"><b>Alano-ai</b></a> 的开源协作记录'
        '　·　<a href="https://github.com/orgs/Alano-Labs/repositories">浏览 Fork</a>'
        '　·　<a href="https://github.com/Alano-Labs/.github/actions/workflows/profile.yml">同步记录</a></p>',
        "",
        '<p align="center">',
        f"<b>{len(projects)}</b>&nbsp;个项目　·　<b>{merged+opened+closed}</b>&nbsp;个 PR　·　"
        f"<b>{merged}</b>&nbsp;已合并　·　<b>{opened}</b>&nbsp;进行中　·　<b>{closed}</b>&nbsp;关闭未合并",
        "</p>",
        "",
        "## 已合并的改进", "",
        "**[Horizon](https://github.com/horizon-rust/horizon)　·　Windows 测试兼容性**<br>",
        "服务器面板测试统一使用 UTF-8 读写文件，并在 Windows 上通过 Bash 运行测试脚本。"
        "[查看改动 ↗](https://github.com/horizon-rust/horizon/pull/24928/files)", "",
        "**[GitHub 中文化](https://github.com/maboloshi/github-chinese)　·　成就页面**<br>",
        "修正成就历史中的访问状态和序数译文，让中文用户更容易读懂解锁记录。"
        "[查看改动 ↗](https://github.com/maboloshi/github-chinese/pull/887/files)", "",
    ]
    topics = {
        "Chevey339/kelivo": {
            "1752": "定时任务", "1754": "自定义请求头", "1755": "长名称换行",
            "1756": "阅读位置恢复", "1760": "子智能体界面", "1761": "输入框首字母大写",
        },
        "tiagonmas/Windows-Loopback-Exemption-Manager": {"8": "Windows 11 界面与深色模式"},
    }
    if opened:
        lines.extend(["## 正在协作", ""])
        for repo, groups in sorted(projects.items()):
            if not groups["open"]:
                continue
            links = []
            for link in groups["open"]:
                number = link.split("]")[0][2:]
                label = topics.get(repo, {}).get(number, "#" + number)
                links.append(link.replace("#" + number, label))
            name = repo.split("/")[1].replace("-", " ")
            lines.extend([f"**[{name}](https://github.com/{repo})**　·　" + " · ".join(links), ""])
    lines.extend([
        "---", "", "<details>", "<summary>展开全部 PR，按上游项目查看</summary>", "",
        "| 上游项目 | 已合并 | 进行中 | 关闭未合并 |", "|---|---|---|---|",
    ])
    for repo, groups in sorted(projects.items(), key=lambda pair: pair[0].lower()):
        cells = [" ".join(links) or "—" for links in groups.values()]
        lines.append(f"| [{repo}](https://github.com/{repo}) | " + " | ".join(cells) + " |")
    lines.extend(["", "</details>", "", "每天自动同步公开 PR，包含组织成立前的贡献。"
                  "[统计范围](https://github.com/Alano-Labs/.github/blob/main/update.py)", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    Path("profile/README.md").write_bytes(render(fetch()).encode("utf-8"))
