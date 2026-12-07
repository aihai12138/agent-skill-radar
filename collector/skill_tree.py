"""从 GitHub tree 里找出 SKILL.md 和 README。"""


def blobs(tree):
    return [item for item in (tree or {}).get("tree", []) if item.get("type") == "blob"]


def find_skill_paths(tree):
    paths = [
        item["path"] for item in blobs(tree)
        if item.get("path", "").lower().endswith("skill.md")
    ]
    return sorted(paths)


def find_readme_path(tree):
    candidates = [
        item["path"] for item in blobs(tree)
        if item.get("path", "").split("/")[-1].lower().startswith("readme")
    ]
    if not candidates:
        return None
    return sorted(candidates, key=lambda p: (p.count("/"), len(p)))[0]
