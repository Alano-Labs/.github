"""Generate the public organization profile using GitHub CLI."""
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

EXTERNAL = ("is:public -user:Alano-ai -org:ocean-lab-fjcpc -org:ProjectArenaLab "
            "-org:Alano-Labs -org:fjcpc-infosec")
AUTHOR_ID = 119793584
HIGHLIGHTS = {
    ("openclaw/openclaw", 194337): (
        "Windows 命令查找", 8018693030,
        "用批处理脚本和 Node 可执行文件复现目录名含分号时的查找失败。"
        "本地修复后，12 组命令全部执行成功。",
    ),
    ("openclaw/openclaw", 155600): (
        "聊天记录去重", 8018697238,
        "用模拟的 Claude 历史记录对比两种索引。轮次标识匹配时，"
        "单个和多个附件都只显示一条记录。",
    ),
}


def search(query):
    seen = set()
    for page in range(1, 11):
        raw = subprocess.check_output([
            "gh", "api", "-X", "GET", "search/issues", "-f", "q=" + query + " " + EXTERNAL,
            "-f", "per_page=100", "-f", f"page={page}", "-f", "sort=created",
        ])
        result = json.loads(raw)
        if result["incomplete_results"]:
            raise RuntimeError("Incomplete search")
        for item in result["items"]:
            url = item["html_url"]
            if url in seen:
                raise ValueError("Duplicate search result")
            seen.add(url)
            yield item
        if len(seen) == result["total_count"]:
            return
    raise RuntimeError("Search exceeded GitHub's 1000-result limit")


def parse_url(item, kind):
    match = re.fullmatch(rf"https://github.com/([\w.-]+/[\w.-]+)/{kind}/(\d+)", item["html_url"])
    if not match or item["state"] not in ("open", "closed"):
        raise ValueError("Unexpected search result")
    return match[1], int(match[2])


def fetch():
    for pr in search("is:pr author:Alano-ai"):
        repo, number = parse_url(pr, "pull")
        if pr["user"]["id"] != AUTHOR_ID:
            raise ValueError("Unexpected author")
        state = "merged" if pr["pull_request"]["merged_at"] else pr["state"]
        yield repo, state, f"[#{number}]({pr['html_url']})"


def fetch_issues():
    issues = {}
    for qualifier in ("author", "commenter"):
        for item in search(f"is:issue {qualifier}:Alano-ai"):
            key = parse_url(item, "issues")
            role = "提出" if item["user"]["id"] == AUTHOR_ID else "参与讨论"
            issues[key] = (role, "开放" if item["state"] == "open" else "已关闭")
    return issues


def render(records, issues):
    projects = defaultdict(lambda: {"merged": [], "open": [], "closed": []})
    for repo, state, link in records:
        projects[repo][state].append(link)
    merged, opened, closed = [
        sum(len(p[key]) for p in projects.values()) for key in ("merged", "open", "closed")
    ]
    if not projects or not issues:
        raise RuntimeError("Empty contribution data, keeping the previous profile")
    repos = {repo.lower() for repo in projects} | {repo.lower() for repo, _ in issues}
    authored = sum(role == "提出" for role, _ in issues.values())
    lines = [
        '![Alano-Labs · 开源协作](https://raw.githubusercontent.com/Alano-Labs/.github/main/profile/cover.svg)',
        "",
        '<p align="center"><a href="https://github.com/Alano-ai"><b>Alano-ai</b></a> 的开源协作记录'
        '　·　<a href="https://github.com/orgs/Alano-Labs/repositories">浏览 Fork</a>'
        '　·　<a href="https://github.com/Alano-Labs/.github/actions/workflows/profile.yml">同步记录</a></p>',
        "",
        '<p align="center">',
        f"<b>{len(repos)}</b>&nbsp;个项目　·　<b>{merged+opened+closed}</b>&nbsp;个 PR　·　<b>{len(issues)}</b>&nbsp;个 Issue<br>",
        "PR　"
        f"<b>{merged}</b>&nbsp;已合并　·　<b>{opened}</b>&nbsp;进行中　·　<b>{closed}</b>&nbsp;关闭未合并",
        f"<br>Issue　<b>{authored}</b>&nbsp;提出　·　<b>{len(issues)-authored}</b>&nbsp;参与讨论",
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
    lines.extend(["## 问题复现与验证", ""])
    for key, (title, comment, summary) in HIGHLIGHTS.items():
        if key not in issues:
            continue
        repo, number = key
        url = f"https://github.com/{repo}/issues/{number}"
        lines.extend([
            f"**[OpenClaw #{number}]({url})　·　{title}**　{issues[key][1]}<br>",
            f"{summary} [查看验证记录 ↗]({url}#issuecomment-{comment})", "",
        ])
    lines.extend([
        "<details>", f"<summary>展开全部 {len(issues)} 个 Issue</summary>", "",
        "| 上游项目 | Issue | 参与方式 | 状态 |", "|---|---|---|---|",
    ])
    for (repo, number), (role, status) in sorted(issues.items()):
        url = f"https://github.com/{repo}"
        lines.append(f"| [{repo}]({url}) | [#{number}]({url}/issues/{number}) | {role} | {status} |")
    lines.extend(["", "</details>", ""])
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
    lines.extend(["", "</details>", "", "每天同步公开的上游 PR 和 Issue。同一 Issue 只计一次，自己提出后再评论仍计为提出。"
                  "[统计范围](https://github.com/Alano-Labs/.github/blob/main/update.py)", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    Path("profile/README.md").write_bytes(render(fetch(), fetch_issues()).encode("utf-8"))
