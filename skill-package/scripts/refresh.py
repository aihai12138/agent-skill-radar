"""刷新目录快照。仅在 agent-skill-radar 项目仓库内可用。"""
import argparse
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=50)
    args = parser.parse_args()

    pipeline = PROJECT_ROOT / "run_pipeline.py"
    if not pipeline.exists():
        print("当前 skill 包不在 agent-skill-radar 项目目录内，无法刷新。")
        print("请在项目根目录运行：python run_pipeline.py")
        return

    command = [sys.executable, str(pipeline), "--limit", str(args.limit)]
    print("运行：", " ".join(command))
    result = subprocess.run(command, cwd=str(PROJECT_ROOT), check=False)
    if result.returncode != 0:
        print(f"刷新失败，退出码：{result.returncode}")
    else:
        print("刷新完成。")


if __name__ == "__main__":
    main()
