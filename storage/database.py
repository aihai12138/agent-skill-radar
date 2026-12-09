"""SQLite 存储：仓库、技能、风险证据。写入幂等，方便重复采集。"""
import json
import sqlite3
from datetime import datetime, timezone

from config.settings import DB_PATH


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _dump(value):
    return json.dumps(value or {}, ensure_ascii=False, default=str)


class Database:
    def __init__(self, path=None):
        self.path = str(path or DB_PATH)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.init_db()

    def init_db(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS repos (
                full_name TEXT PRIMARY KEY,
                description TEXT,
                stars INTEGER DEFAULT 0,
                forks INTEGER DEFAULT 0,
                open_issues INTEGER DEFAULT 0,
                language TEXT,
                license TEXT,
                topics TEXT,
                created_at TEXT,
                pushed_at TEXT,
                default_branch TEXT,
                url TEXT,
                collected_at TEXT,
                raw_json TEXT
            );

            CREATE TABLE IF NOT EXISTS skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                repo_full_name TEXT NOT NULL,
                path TEXT NOT NULL,
                name TEXT,
                description TEXT,
                category TEXT,
                quality_score REAL DEFAULT 0,
                risk_level TEXT DEFAULT 'low',
                popularity_score REAL DEFAULT 0,
                chinese_friendly INTEGER DEFAULT 0,
                platforms TEXT,
                install_commands TEXT,
                source_url TEXT,
                content TEXT,
                parsed_json TEXT,
                collected_at TEXT,
                UNIQUE(repo_full_name, path)
            );

            CREATE TABLE IF NOT EXISTS findings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                skill_id INTEGER NOT NULL,
                rule_id TEXT,
                label TEXT,
                severity TEXT,
                count INTEGER DEFAULT 0,
                location TEXT,
                evidence TEXT,
                collected_at TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_skills_repo ON skills(repo_full_name);
            CREATE INDEX IF NOT EXISTS idx_skills_category ON skills(category);
        """)
        # 老库迁移：补 location 列
        cols = {r[1] for r in self.conn.execute("PRAGMA table_info(findings)")}
        if "location" not in cols:
            self.conn.execute("ALTER TABLE findings ADD COLUMN location TEXT")
        self.conn.commit()

    def save_repo(self, repo):
        self.conn.execute("""
            INSERT OR REPLACE INTO repos (
                full_name, description, stars, forks, open_issues, language,
                license, topics, created_at, pushed_at, default_branch,
                url, collected_at, raw_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            repo.get("full_name"),
            repo.get("description"),
            repo.get("stars", 0),
            repo.get("forks", 0),
            repo.get("open_issues", 0),
            repo.get("language"),
            repo.get("license"),
            _dump(repo.get("topics")),
            repo.get("created_at"),
            repo.get("pushed_at"),
            repo.get("default_branch"),
            repo.get("url"),
            _now(),
            _dump(repo.get("raw_json")),
        ))
        self.conn.commit()

    def save_skill(self, row, findings):
        values = (
            row.get("name"),
            row.get("description"),
            row.get("category"),
            row.get("quality_score", 0),
            row.get("risk_level", "low"),
            row.get("popularity_score", 0),
            1 if row.get("chinese_friendly") else 0,
            _dump(row.get("platforms")),
            _dump(row.get("install_commands")),
            row.get("source_url"),
            row.get("content"),
            _dump(row.get("parsed_json")),
            _now(),
            row.get("repo_full_name"),
            row.get("path"),
        )
        existing = self.conn.execute(
            "SELECT id FROM skills WHERE repo_full_name = ? AND path = ?",
            (row.get("repo_full_name"), row.get("path")),
        ).fetchone()
        if existing:
            skill_id = existing["id"]
            self.conn.execute("""
                UPDATE skills SET
                    name = ?, description = ?, category = ?,
                    quality_score = ?, risk_level = ?, popularity_score = ?,
                    chinese_friendly = ?, platforms = ?, install_commands = ?,
                    source_url = ?, content = ?, parsed_json = ?, collected_at = ?
                WHERE id = ?
            """, (*values[:-2], skill_id))
        else:
            cursor = self.conn.execute("""
                INSERT INTO skills (
                    repo_full_name, path, name, description, category,
                    quality_score, risk_level, popularity_score,
                    chinese_friendly, platforms, install_commands,
                    source_url, content, parsed_json, collected_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                row.get("repo_full_name"), row.get("path"),
                *values[:-2],
            ))
            skill_id = cursor.lastrowid
        self.conn.execute("DELETE FROM findings WHERE skill_id = ?", (skill_id,))
        for finding in findings or []:
            self.conn.execute("""
                INSERT INTO findings (
                    skill_id, rule_id, label, severity, count, location, evidence, collected_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                skill_id,
                finding.get("rule_id"),
                finding.get("label"),
                finding.get("severity"),
                finding.get("count", 0),
                finding.get("location"),
                _dump(finding.get("evidence")),
                _now(),
            ))
        self.conn.commit()
        return skill_id

    def all_skills(self):
        rows = self.conn.execute("""
            SELECT s.*, r.stars, r.forks, r.pushed_at, r.language,
                   r.url AS repo_url, r.description AS repo_description
            FROM skills s
            LEFT JOIN repos r ON r.full_name = s.repo_full_name
            ORDER BY s.popularity_score DESC, s.name
        """).fetchall()
        return [dict(row) for row in rows]

    def get_skill(self, skill_id):
        row = self.conn.execute("""
            SELECT * FROM skills WHERE id = ?
        """, (skill_id,)).fetchone()
        if not row:
            return None
        skill = dict(row)
        skill["findings"] = [
            dict(f) for f in self.conn.execute(
                "SELECT * FROM findings WHERE skill_id = ? ORDER BY severity DESC",
                (skill_id,),
            ).fetchall()
        ]
        return skill

    def counts(self):
        def one(sql):
            return self.conn.execute(sql).fetchone()[0]
        return {
            "repos": one("SELECT COUNT(*) FROM repos"),
            "skills": one("SELECT COUNT(*) FROM skills"),
            "chinese_friendly": one("SELECT COUNT(*) FROM skills WHERE chinese_friendly = 1"),
            "high_risk": one("SELECT COUNT(*) FROM skills WHERE risk_level = 'high'"),
        }

    def close(self):
        self.conn.close()
