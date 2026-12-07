"""GitHub API 最小客户端：统一节流、重试、错误说明。"""
import time
from urllib.parse import quote

import requests

from config import settings


class GitHubClient:
    def __init__(self, token=None, timeout=None):
        self.token = token if token is not None else settings.GITHUB_TOKEN
        self.timeout = timeout or settings.REQUEST_TIMEOUT
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/vnd.github+json",
            "User-Agent": settings.USER_AGENT,
            "X-GitHub-Api-Version": "2022-11-28",
        })
        if self.token:
            self.session.headers["Authorization"] = f"Bearer {self.token}"

    def request(self, path, params=None, headers=None, raw=False):
        url = path if path.startswith("http") else f"{settings.GITHUB_API_BASE}{path}"
        for attempt in range(4):
            response = self.session.get(
                url, params=params, headers=headers, timeout=self.timeout
            )
            if response.status_code in (403, 429):
                remaining = response.headers.get("X-RateLimit-Remaining")
                if remaining == "0" and not self.token:
                    raise RuntimeError(
                        "GitHub API 匿名额度已用完。请在 .env 里设置 GITHUB_TOKEN。"
                    )
                if attempt < 3:
                    reset = response.headers.get("X-RateLimit-Reset")
                    if reset:
                        wait = max(1, min(60, int(reset) - int(time.time()) + 1))
                    else:
                        wait = 2 ** attempt
                    time.sleep(wait)
                    continue
            if response.status_code == 404:
                return None
            response.raise_for_status()
            if raw:
                return response.text
            return response.json()
        return None

    def get_repo(self, full_name):
        data = self.request(f"/repos/{full_name}")
        if not data:
            return None
        license_info = data.get("license") or {}
        return {
            "full_name": data.get("full_name"),
            "description": data.get("description") or "",
            "stars": data.get("stargazers_count", 0),
            "forks": data.get("forks_count", 0),
            "open_issues": data.get("open_issues_count", 0),
            "language": data.get("language") or "",
            "license": license_info.get("spdx_id") or "",
            "topics": data.get("topics") or [],
            "created_at": data.get("created_at") or "",
            "pushed_at": data.get("pushed_at") or "",
            "default_branch": data.get("default_branch") or "main",
            "url": data.get("html_url") or "",
            "raw_json": data,
        }

    def get_tree(self, full_name, branch="main"):
        return self.request(
            f"/repos/{full_name}/git/trees/{quote(branch, safe='')}",
            params={"recursive": "1"},
        )

    def get_file_text(self, full_name, path):
        encoded = quote(path, safe="/")
        return self.request(
            f"/repos/{full_name}/contents/{encoded}",
            headers={"Accept": "application/vnd.github.raw+json"},
            raw=True,
        )
