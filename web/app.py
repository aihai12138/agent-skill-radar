"""Streamlit 看板：有产品感的 Agent Skill 目录、榜单、详情与安装指引。"""
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config.settings import RESULTS_DIR, ROOT
from storage.database import Database

PLAIN_PATH = ROOT / "skill-package" / "references" / "plain_language.json"

st.set_page_config(
    page_title="Agent Skill Radar · AI 技能雷达",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CSS = """
<style>
  .block-container {padding-top: 2rem; padding-bottom: 3rem;}
  .hero {background: linear-gradient(135deg,#1f2937 0%,#111827 55%,#0f172a 100%);
         border-radius: 18px; padding: 34px 38px; color: #f9fafb; margin-bottom: 22px;}
  .hero h1 {margin:0 0 8px 0; font-size: 34px; letter-spacing: .5px;}
  .hero p {margin:0; color:#cbd5e1; font-size:15px; line-height:1.7;}
  .hero .pill {display:inline-block; background:rgba(96,165,250,.18); color:#bfdbfe;
               border:1px solid rgba(96,165,250,.35); border-radius:999px;
               padding:4px 12px; font-size:12px; margin-right:8px; margin-bottom:12px;}
  .kpi {background:#ffffff; border:1px solid #e5e7eb; border-radius:14px;
        padding:18px 20px; box-shadow:0 1px 3px rgba(0,0,0,.04);}
  .kpi .num {font-size:30px; font-weight:700; color:#111827; line-height:1.1;}
  .kpi .lab {font-size:13px; color:#6b7280; margin-top:6px;}
  .card {background:#ffffff; border:1px solid #e5e7eb; border-radius:14px;
         padding:20px 22px; margin:10px 0; box-shadow:0 1px 3px rgba(0,0,0,.04);}
  .rank {display:inline-flex; align-items:center; justify-content:center;
         width:30px; height:30px; border-radius:50%; font-weight:700; font-size:14px;
         color:#fff; margin-right:10px;}
  .r1{background:linear-gradient(135deg,#f59e0b,#d97706);}
  .r2{background:linear-gradient(135deg,#94a3b8,#64748b);}
  .r3{background:linear-gradient(135deg,#d97706,#b45309);}
  .rn{background:#e5e7eb; color:#374151;}
  .tag {display:inline-block; border-radius:8px; padding:2px 9px; font-size:12px;
        margin:2px 5px 2px 0; background:#eef2ff; color:#4338ca;}
  .tag-zh {background:#ecfdf5; color:#047857;}
  .tag-risk {background:#fef2f2; color:#b91c1c;}
  .tag-ok {background:#f0fdf4; color:#15803d;}
  .muted {color:#6b7280; font-size:13px;}
  .divider {height:1px; background:#e5e7eb; margin:18px 0;}
  h2.section {font-size:22px; margin-top:26px; margin-bottom:6px;}
  .install-step {background:#f8fafc; border-left:4px solid #2563eb; border-radius:8px;
                 padding:12px 16px; margin:8px 0;}
</style>
"""


@st.cache_data(ttl=120)
def load_rows():
    return Database().all_skills()


def as_list(value):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return []
    return value or []


def load_plain_map():
    with open(PLAIN_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def short_date(value):
    return str(value or "")[:10]


def content_grade(length):
    if length > 500:
        return "完整正文", "tag-ok"
    if length > 100:
        return "含说明片段", "tag-zh"
    return "仅索引", ""


def rank_badge(index):
    cls = "r1" if index == 1 else "r2" if index == 2 else "r3" if index == 3 else "rn"
    return f'<span class="rank {cls}">{index}</span>'


st.markdown(CSS, unsafe_allow_html=True)

rows = load_rows()
db = Database()
plain_map = load_plain_map()

# ---------- Hero ----------
st.markdown(
    """
    <div class="hero">
      <span class="pill">真实 GitHub 数据</span>
      <span class="pill">热度优先 · 更新加权</span>
      <span class="pill">证据化质检</span>
      <h1>🧭 Agent Skill Radar</h1>
      <p>给 AI 技能生态做一个「导购员 + 检查员」：从公开 GitHub 仓库里整理真实的 SKILL.md，
      用大白话告诉你每个技能干啥、适不适合你、怎么装、有没有坑。<br>
      <b>不自动安装、不执行脚本、不把 Star 当成质量。</b></p>
    </div>
    """,
    unsafe_allow_html=True,
)

if not rows:
    st.warning("数据库还没有数据。先运行：`python run_import_expanded.py`")
    st.stop()

counts = db.counts()
full = sum(1 for r in rows if len((r.get("content") or "")) > 500)
k1, k2, k3, k4, k5 = st.columns(5)
for col, num, lab in [
    (k1, counts["skills"], "收录技能"),
    (k2, counts["repos"], "覆盖仓库"),
    (k3, full, "完整正文"),
    (k4, counts["chinese_friendly"], "中文友好"),
    (k5, counts["high_risk"], "高风险提示"),
]:
    with col:
        st.markdown(
            f'<div class="kpi"><div class="num">{num}</div><div class="lab">{lab}</div></div>',
            unsafe_allow_html=True,
        )

page = st.radio(
    "导航",
    ["🏠 首页榜单", "🔍 搜索筛选", "📄 技能详情", "📦 怎么安装使用", "✅ 验证与局限"],
    horizontal=True,
    label_visibility="collapsed",
)
st.markdown("---")

categories = sorted({row.get("category") or "其他" for row in rows})


def sorted_by_hot(subset):
    return sorted(
        subset,
        key=lambda r: (r.get("popularity_score") or 0, r.get("name") or ""),
        reverse=True,
    )


# ================= 首页榜单 =================
if "首页榜单" in page:
    st.markdown("## 一眼看懂生态分布")
    left, right = st.columns([1, 1])
    with left:
        cat_counts = Counter((r.get("category") or "其他") for r in rows)
        fig = px.bar(
            x=list(cat_counts.values()),
            y=list(cat_counts.keys()),
            orientation="h",
            labels={"x": "技能数", "y": ""},
            title="各类别技能数量",
            color=list(cat_counts.values()),
            color_continuous_scale="Blues",
        )
        fig.update_layout(height=380, showlegend=False, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig, width="stretch")
    with right:
        top_repos = Counter((r.get("repo_full_name") or "") for r in rows).most_common(10)
        fig2 = px.bar(
            x=[c for _, c in top_repos],
            y=[n.split("/")[-1] for n, _ in top_repos],
            orientation="h",
            labels={"x": "技能数", "y": ""},
            title="技能最多的仓库 Top 10",
            color=[c for _, c in top_repos],
            color_continuous_scale="Teal",
        )
        fig2.update_layout(height=380, showlegend=False, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig2, width="stretch")

    st.markdown('<h2 class="section">🔥 热门技能 Top 榜</h2>', unsafe_allow_html=True)
    st.caption("默认按热度（Star / Fork + 近期更新加权）排序。风险标签只提示，不代表安全认证。")
    selected_category = st.selectbox("选择一个类别", ["全部类别"] + categories, key="home_cat")
    subset = rows if selected_category == "全部类别" else [
        r for r in rows if (r.get("category") or "其他") == selected_category
    ]
    top = sorted_by_hot(subset)[:10]

    cards = []
    for i, r in enumerate(top, 1):
        grade, gcls = content_grade(len((r.get("content") or "")))
        zh = '<span class="tag tag-zh">中文友好</span>' if r.get("chinese_friendly") else ""
        risk = r.get("risk_level") or "low"
        rcls = "tag-risk" if risk == "high" else "tag-ok"
        cards.append(
            f'<div class="card">'
            f'{rank_badge(i)} <b style="font-size:16px;">{r.get("name")}</b><br>'
            f'<span class="muted">{r.get("repo_full_name")} · ⭐ {r.get("stars") or 0:,}</span><br>'
            f'<span style="font-size:13px; color:#374151;">{(r.get("description") or "")[:160]}</span><br>'
            f'<div style="margin-top:8px;">'
            f'<span class="tag">{r.get("category") or "其他"}</span>'
            f'<span class="tag {gcls}">{grade}</span>'
            f'{zh}<span class="tag {rcls}">风险 {risk}</span>'
            f"</div></div>"
        )
    st.markdown("".join(cards), unsafe_allow_html=True)
    st.info(
        "💡 想让 AI 直接帮你挑？看「📦 怎么安装使用」页，复制一句话发给你正在用的 AI 即可。"
    )

# ================= 搜索筛选 =================
elif "搜索筛选" in page:
    st.markdown("## 搜索与筛选")
    keyword = st.text_input("搜技能名、用途或仓库（支持多个词，如 `code review`）").strip().lower()
    col1, col2, col3 = st.columns(3)
    with col1:
        selected_category = st.selectbox("类别", ["全部"] + categories)
    with col2:
        risk_filter = st.selectbox("风险等级", ["全部", "low", "medium", "high"])
    with col3:
        sort_mode = st.selectbox("排序", ["热度优先", "最近更新", "质量优先"])
    chinese_only = st.checkbox("只看中文友好")

    filtered = []
    for r in rows:
        haystack = " ".join([
            str(r.get("name") or ""),
            str(r.get("description") or ""),
            str(r.get("repo_full_name") or ""),
        ]).lower()
        terms = [t for t in keyword.split() if t]
        if terms and not all(t in haystack for t in terms):
            continue
        if selected_category != "全部" and (r.get("category") or "其他") != selected_category:
            continue
        if risk_filter != "全部" and r.get("risk_level") != risk_filter:
            continue
        if chinese_only and not r.get("chinese_friendly"):
            continue
        filtered.append(r)

    if sort_mode == "最近更新":
        filtered.sort(key=lambda r: short_date(r.get("pushed_at")), reverse=True)
    elif sort_mode == "质量优先":
        filtered.sort(key=lambda r: (r.get("quality_score") or 0, r.get("popularity_score") or 0), reverse=True)
    else:
        filtered = sorted_by_hot(filtered)

    st.caption(f"命中 {len(filtered)} 个技能，下面显示前 40 个")
    display = pd.DataFrame([{
        "技能": r.get("name"),
        "类别": r.get("category"),
        "仓库": r.get("repo_full_name"),
        "★": r.get("stars") or 0,
        "热度": round(r.get("popularity_score") or 0, 1),
        "质量": round(r.get("quality_score") or 0, 1),
        "风险": r.get("risk_level"),
        "中文": "是" if r.get("chinese_friendly") else "否",
        "语言": r.get("language") or "",
    } for r in filtered[:40]])
    st.dataframe(display, width="stretch", hide_index=True)
    if filtered:
        st.caption("提示：在「技能详情」页输入技能名或 ID 可看大白话和安装方法。")

# ================= 技能详情 =================
elif "技能详情" in page:
    st.markdown("## 技能详情")
    choices = {
        f"{r.get('name')} · {r.get('repo_full_name')}": r["id"]
        for r in rows
    }
    selected = st.selectbox("选择一个技能", sorted(choices))
    skill = db.get_skill(choices[selected])
    if not skill:
        st.warning("没有找到这个技能")
    else:
        grade, gcls = content_grade(len((skill.get("content") or "")))
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("热度", round(skill.get("popularity_score") or 0, 1))
        m2.metric("质量", round(skill.get("quality_score") or 0, 1))
        m3.metric("风险", skill.get("risk_level") or "low")
        m4.metric("中文友好", "是" if skill.get("chinese_friendly") else "否")

        st.markdown(
            f'<div class="card">'
            f'<h2 style="margin-top:0;">{skill.get("name")}</h2>'
            f'<div class="muted">{skill.get("repo_full_name")} · ⭐ {skill.get("stars") or 0:,} · '
            f'更新 {short_date(skill.get("pushed_at"))}</div>'
            f'<div class="divider"></div>'
            f'<div style="font-size:14px; color:#374151;">{skill.get("description") or "暂无描述"}</div>'
            f'<div style="margin-top:10px;">'
            f'<span class="tag">{skill.get("category") or "其他"}</span>'
            f'<span class="tag {gcls}">{grade}</span>'
            + ('<span class="tag tag-zh">中文友好</span>' if skill.get("chinese_friendly") else "")
            + f"</div></div>",
            unsafe_allow_html=True,
        )

        plain = plain_map.get(skill.get("category") or "其他", plain_map["其他"])
        with st.container(border=True):
            st.markdown("### 💬 大白话：它到底干什么")
            st.markdown(plain["plain"])
            st.markdown(f"**✅ 你需要它，如果**：{plain['need']}")
            st.markdown(f"**⏭️ 可以先不装，如果**：{plain['skip']}")
            st.markdown(f"**🗣️ 照着说**：`{plain['example']}`")

        with st.expander("📦 怎么装 & 兼容平台", expanded=True):
            st.markdown("**兼容平台**")
            st.markdown("、".join(as_list(skill.get("platforms"))) or "未自动识别，请看源文件")
            st.markdown("**安装命令**（由项目公开信息提取，不保证适用，执行前请自行确认）")
            commands = as_list(skill.get("install_commands"))
            if commands:
                for command in commands:
                    st.code(command, language="bash")
            else:
                st.markdown("该技能的 README 未明确给出安装命令，可复制下面的话让 AI 帮你装。")
            st.code(
                f"请帮我把 {skill.get('source_url')} 这个技能安装好，"
                "安装前先告诉我它会用到哪些工具和权限，我来确认。",
                language="text",
            )

        with st.expander("🔎 风险证据"):
            findings = skill.get("findings") or []
            if not findings:
                st.success("未命中静态风险规则。注意：这不等于绝对安全。")
            else:
                severity_zh = {"info": "信息", "low": "低", "medium": "中", "high": "高"}
                for finding in findings:
                    label = finding.get("label") or finding.get("rule_id")
                    severity = severity_zh.get(finding.get("severity"), finding.get("severity"))
                    st.markdown(f"- **{label}**（{severity}，命中 {finding.get('count', 0)} 次）")
                    for evidence in as_list(finding.get("evidence"))[:5]:
                        st.code(evidence)

        st.markdown(
            f"**源文件**：[在 GitHub 打开]({skill.get('source_url')}) · "
            f"**路径**：`{skill.get('path')}`"
        )
        with st.expander("查看原始 SKILL.md / 片段"):
            st.code(skill.get("content") or "", language="markdown")

# ================= 安装使用 =================
elif "安装使用" in page:
    st.markdown("## 📦 怎么安装、怎么使用（傻瓜版）")
    st.markdown(
        '<div class="card">'
        '<h3 style="margin-top:0;">先说人话：这是什么？</h3>'
        "<p>这个工具像一个「AI 技能导购员 + 检查员」。你不用懂 GitHub、不用懂英文 README，"
        "只要把一句话发给你的 AI，它就帮你从一堆技能里挑出合适的，"
        "并用大白话告诉你：这个技能干啥、你要不要、怎么装、有没有坑。</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    st.markdown("### 第 1 步：安装这个「导购员」")
    tab1, tab2, tab3 = st.tabs(["🤖 Claude / Codex / Cursor / WorkBuddy", "💬 豆包等聊天工具", "🛠️ 开发者本地运行"])
    with tab1:
        st.markdown(
            "这些工具支持安装 skill。把下面这句话**原样复制**发给你正在用的 AI，它就会自己装："
        )
        st.code(
            "请帮我把 https://github.com/aihai12138/agent-skill-radar 仓库里的 "
            "skill-package 安装成一个叫 agent-skill-radar 的技能，"
            "装好后告诉我可以用哪三句话开始。",
            language="text",
        )
        st.caption("装完后，直接说第 2 步那些话就行。")
    with tab2:
        st.markdown(
            "豆包这类聊天工具**不能直接装 skill**。你可以先复制这句，让它用大白话帮你判断需不需要："
        )
        st.code(
            "我还不会装 AI 技能，请你用大白话告诉我：agent-skill-radar 这个工具是干什么的，"
            "我需不需要它，以及我该怎么开始。",
            language="text",
        )
        st.caption("如果确实要用完整功能，需要在支持 skill 的 AI 编程工具里安装。")
    with tab3:
        st.code(
            "pip install -r requirements.txt\n"
            "python run_import_expanded.py\n"
            "streamlit run web/app.py",
            language="bash",
        )
        st.caption("然后在本机打开 Streamlit 提示的地址即可。")

    st.markdown("### 第 2 步：直接这样问它")
    asks = [
        "帮我找一个做代码审查的 skill，用大白话讲清楚它干啥、我需不需要、怎么装。",
        "有没有适合做 PPT 或写文档的 skill？给我挑 3 个，按热门程度排。",
        "这个 skill 会不会乱装东西、乱读密钥？把风险说成人话。",
        "我想让 AI 帮我查资料写报告，应该装哪个 skill？别讲术语。",
        "有没有中文友好的技能？我用的是国产模型。",
    ]
    for a in asks:
        st.markdown(f"- 🗣️ `{a}`")

    st.markdown("### 它不会做什么")
    st.markdown(
        "- ❌ 不会偷偷安装未知 skill\n"
        "- ❌ 不会执行 skill 里的脚本\n"
        "- ❌ 不保证任何 skill 绝对安全\n"
        "- ❌ 不把 Star 高直接说成「好用」"
    )
    st.info("它只做一件事：先把东西讲明白，再让你自己决定。")

# ================= 验证与局限 =================
else:
    st.markdown("## ✅ 验证与局限")
    st.markdown(
        "规则结果必须和人工标注对照才算可信。项目抽取 30 个样本人工标注，"
        "对照自动分类和风险提示是否靠谱。"
    )
    summary_path = RESULTS_DIR / "validation_summary.json"
    if not summary_path.exists():
        st.info("还没有验证结果。运行：`python experiments/validate.py`")
    else:
        with open(summary_path, "r", encoding="utf-8") as f:
            summary = json.load(f)
        v1, v2, v3 = st.columns(3)
        v1.metric("已标注", summary.get("labeled_count", 0))
        v2.metric(
            "分类一致率",
            f"{summary['category_accuracy']:.0%}" if summary.get("category_accuracy") is not None else "N/A",
        )
        v3.metric(
            "风险一致率",
            f"{summary['risk_agreement']:.0%}" if summary.get("risk_agreement") is not None else "N/A",
        )
        if summary.get("note"):
            st.caption(summary["note"])
        with st.expander("原始报告"):
            st.json(summary)

    st.markdown("### 数据边界")
    st.markdown(
        "- 收录含三类：**完整正文**（抓到原文）、**含说明片段**（frontmatter）、**仅索引**（只有路径与元数据）\n"
        "- 热度 ≠ 质量；风险提示 ≠ 安全认证\n"
        "- 只做静态分析，不执行任何外部脚本\n"
        "- 分类和风险规则只能当线索，人工标注一致率不高，已在报告中如实记录"
    )

st.markdown("---")
st.caption("数据来源：公开 GitHub 数据与静态规则 · 快照生成时间见 catalog.json · 热度不等于质量")
