"""刷新目录快照。

两种模式：
1. 默认（客户装包场景）：从 GitHub raw 拉最新 catalog.json 覆盖本地副本，
   不需要项目仓库、不需要 token、不需要联网 API。
2. --local（项目仓库内）：跑 run_pipeline.py 重新在线采集，再重建 catalog。
"""
import argparse
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG_ROOT = HERE.parent
PROJECT_ROOT = PKG_ROOT.parent
LOCAL_CATALOG = PKG_ROOT / "data" / "catalog.json"

RAW_BASE = "https://raw.githubusercontent.com/aihai12138/agent-skill-radar/master"
REMOTE_CATALOG = f"{RAW_BASE}/data/catalog.json"
TIMEOUT = 30


def read_meta(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("generated_at", "unknown"), len(data.get("skills", []))
    except Exception:
        return "unknown", 0


def fetch_remote():
    req = urllib.request.Request(
        REMOTE_CATALOG,
        headers={"User-Agent": "agent-skill-radar/0.2", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        raw = resp.read()
    payload = json.loads(raw.decode("utf-8"))
    if not isinstance(payload, dict) or "skills" not in payload or "generated_at" not in payload:
        raise ValueError("远端快照格式不对（缺 skills / generated_at），已放弃覆盖。")
    return payload


def main():
    parser = argparse.ArgumentParser(description="刷新 skill 目录快照")
    parser.add_argument("--check", action="store_true", help="只比对本地与远端版本，不写入")
    parser.add_argument("--force", action="store_true", help="即使远端不比本地新也覆盖")
    parser.add_argument("--local", action="store_true", help="在项目仓库内重新采集并重建 catalog")
    parser.add_argument("--limit", type=int, default=50, help="--local 模式采集上限")
    args = parser.parse_args()

    if args.local:
        pipeline = PROJECT_ROOT / "run_pipeline.py"
        if not pipeline.exists():
            print("当前不是 agent-skill-radar 项目仓库，无法本地采集。")
            print("去掉 --local 直接运行即可从 GitHub 拉最新快照。")
            return
        cmd = [sys.executable, str(pipeline), "--limit", str(args.limit)]
        print("运行：", " ".join(cmd))
        result = subprocess.run(cmd, cwd=str(PROJECT_ROOT), check=False)
        if result.returncode != 0:
            print(f"采集失败，退出码：{result.returncode}")
        else:
            print("采集与重建完成。")
        return

    local_time, local_count = read_meta(LOCAL_CATALOG)
    print(f"本地快照：{local_time} · {local_count} 个技能")
    try:
        remote = fetch_remote()
    except Exception as exc:
        print(f"拉取远端快照失败：{exc}")
        print("本地快照保持不变，可稍后重试。")
        return

    remote_time = remote.get("generated_at", "unknown")
    remote_count = len(remote.get("skills", []))
    print(f"远端快照：{remote_time} · {remote_count} 个技能")

    if args.check:
        print("仅比对，未写入。想更新请去掉 --check 重新运行。")
        return

    if remote_time == local_time and not args.force:
        print("已是最新版本。")
        return

    LOCAL_CATALOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCAL_CATALOG, "w", encoding="utf-8") as f:
        json.dump(remote, f, ensure_ascii=False, indent=2)
    print(f"已更新本地快照：{LOCAL_CATALOG}")
    print("提示：快照有生成时间，回答用户时如实说明数据可能不是最新的。")


if __name__ == "__main__":
    main()
