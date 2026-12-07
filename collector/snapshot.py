"""从 raw.githubusercontent.com 读取文件内容，绕开 GitHub REST API 的匿名限额。"""
import time
from urllib.parse import quote

import requests

from config.settings import REQUEST_TIMEOUT, USER_AGENT


class RawContentClient:
    def __init__(self, timeout=None):
        self.timeout = timeout or REQUEST_TIMEOUT
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def get(self, full_name, branch, path):
        url = (
            f"https://raw.githubusercontent.com/{full_name}/"
            f"{quote(branch or 'main', safe='')}/{quote(path, safe='/')}"
        )
        for attempt in range(3):
            try:
                response = self.session.get(url, timeout=self.timeout)
            except requests.RequestException:
                time.sleep(0.5 * (attempt + 1))
                continue
            if response.status_code == 200:
                return response.text
            if response.status_code == 404:
                return None
            time.sleep(0.5 * (attempt + 1))
        return None
