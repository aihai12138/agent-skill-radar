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

from config.settings import CATALOG_PATH, RESULTS_DIR, ROOT
from storage.database import Database

PLAIN_PATH = ROOT / "skill-package" / "references" / "plain_language.json"
USAGE_ZH_PATH = ROOT / "data" / "usage_zh.json"
FUN_TAGS_PATH = ROOT / "data" / "fun_tags.json"
RISK_REVIEW_PATH = RESULTS_DIR / "risk_false_positive_review.json"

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
  .tag-fun {background:#fef3c7; color:#92400e; border:1px solid #fde68a;}
  .fun-why {background:#fffbeb; border-left:3px solid #f59e0b; border-radius:6px;
            padding:8px 12px; margin-top:8px; font-size:12.5px; color:#78350f; line-height:1.6;}
  .muted {color:#6b7280; font-size:13px;}
  .grid {display:grid; grid-template-columns:repeat(auto-fit,minmax(330px,1fr)); gap:14px;}
  .divider {height:1px; background:#e5e7eb; margin:18px 0;}
  h2.section {font-size:22px; margin-top:26px; margin-bottom:6px;}
  .install-step {background:#f8fafc; border-left:4px solid #2563eb; border-radius:8px;
                 padding:12px 16px; margin:8px 0;}
  .trust {background:#0f172a; border:1px solid #1e293b; border-radius:14px;
          padding:16px 22px; margin-bottom:18px; color:#e2e8f0;}
  .trust .ttl {font-size:13px; color:#93c5fd; font-weight:600; margin-bottom:10px;}
  .trust .grid {display:flex; flex-wrap:wrap; gap:22px;}
  .trust .item {min-width:120px;}
  .trust .item .v {font-size:20px; font-weight:700; color:#f8fafc;}
  .trust .item .l {font-size:12px; color:#94a3b8; margin-top:3px;}
  .trust .note {font-size:12px; color:#cbd5e1; margin-top:12px; line-height:1.6;}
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


@st.cache_data(ttl=120)
def load_usage_zh():
    with open(USAGE_ZH_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_json_safe(path, default=None):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return default if default is not None else {}


@st.cache_data(ttl=120)
def load_fun_tags():
    data = load_json_safe(FUN_TAGS_PATH, {})
    return data.get("tags", {})


def fun_of(skill_id, fun_tags):
    tag = fun_tags.get(str(skill_id))
    return (tag or {}).get("badge", ""), (tag or {}).get("why", "")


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
usage_zh = load_usage_zh()
fun_tags = load_fun_tags()


def usage_of(skill_id):
    u = usage_zh.get(str(skill_id)) or {}
    return u.get("plain", ""), u.get("need", ""), u.get("avoid", "")

# ---------- Hero ----------
st.markdown(
    """
    <div class="hero">
      <span class="pill">真实 GitHub 数据</span>
      <span class="pill">热度优先 · 更新加权</span>
      <span class="pill">证据化质检</span>
      <h1>🧭 Agent Skill Radar</h1>
      <p>AI 会直接告诉你该装什么 skill——但它也会瞎编。这里是它背后的<b>验货章 + 事实底座</b>：
      从公开 GitHub 仓库整理真实 SKILL.md，用大白话讲清每个技能干啥、适不适合你、怎么装、有没有坑，<b>每条结论都能点开证据自己核对</b>。<br>
      <b>不自动安装、不执行脚本、不把 Star 当成质量、不下「安全/不安全」的绝对结论。</b></p>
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
    ["🏠 首页榜单", "🔍 搜索筛选", "🧩 场景套餐", "📚 仓库视角", "📄 技能详情", "📦 怎么安装使用", "✅ 验证与局限"],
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
    # 信任卡：先交代数据是什么、有多全、哪里不靠谱，再谈别的
    catalog_meta = load_json_safe(CATALOG_PATH, {})
    risk_review = load_json_safe(RISK_REVIEW_PATH, {})
    snapshot = str(catalog_meta.get("generated_at") or "unknown")[:10]
    high = risk_review.get("high_review") or {}
    fp_total = high.get("total") or 0
    # 文档/报告统一按截断口径写 18.7%（3/16），这里保持一致
    fp_rate = f"{int(high['false_positive'] / fp_total * 1000) / 10:.1f}%" if high.get("false_positive") is not None and fp_total else "N/A"
    st.markdown(
        f'<div class="trust">'
        f'<div class="ttl">🛡️ 先把话说在前面 · 这是验货数据，不是安全认证</div>'
        f'<div class="grid">'
        f'<div class="item"><div class="v">{snapshot}</div><div class="l">快照日期（非实时）</div></div>'
        f'<div class="item"><div class="v">{counts["skills"]} / {counts["repos"]}</div><div class="l">技能 / 覆盖仓库</div></div>'
        f'<div class="item"><div class="v">{full}</div><div class="l">完整正文（看得最清）</div></div>'
        f'<div class="item"><div class="v">{fp_rate}</div><div class="l">高风险人工核验误报率</div></div>'
        f'</div>'
        f'<div class="note">规则结果只当线索，不当结论：分类一致率 30.0%、风险一致率 56.7%（30 个人工标注样本）。'
        f'风险提示带 GitHub 原文行号链接，可点开自己核对；<b>这里不承诺零误报，也不说某个 skill「安全」或「不安全」。</b></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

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

    board_view = st.radio(
        "榜单视图",
        ["🔥 热门技能 Top 榜", "🎭 有趣的玩意"],
        horizontal=True,
        key="board_view",
        label_visibility="collapsed",
    )

    if board_view.startswith("🔥"):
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
            plain, need, avoid = usage_of(r["id"])
            badge, _why = fun_of(r["id"], fun_tags)
            fun_tag_html = f'<span class="tag tag-fun">{badge}</span>' if badge else ""
            cards.append(
                f'<div class="card">'
                f'{rank_badge(i)} <b style="font-size:16px;">{r.get("name")}</b>'
                f'<span class="muted" style="margin-left:10px;">{r.get("repo_full_name")} · ⭐ {r.get("stars") or 0:,}</span>'
                f'<div style="font-size:14px; color:#111827; margin-top:10px; line-height:1.6;">'
                f'🎯 {plain}</div>'
                f'<div style="font-size:12.5px; color:#047857; margin-top:6px;">✅ {need}</div>'
                f'<div style="font-size:12.5px; color:#b91c1c; margin-top:3px;">⏭️ {avoid}</div>'
                f'<div style="margin-top:10px;">'
                f'<span class="tag">{r.get("category") or "其他"}</span>'
                f'<span class="tag {gcls}">{grade}</span>'
                f'{zh}<span class="tag {rcls}">风险 {risk}</span>{fun_tag_html}'
                f"</div></div>"
            )
        st.markdown("".join(cards), unsafe_allow_html=True)
        st.info(
            "💡 想让 AI 直接帮你挑？看「📦 怎么安装使用」页，复制一句话发给你正在用的 AI 即可。"
        )
    else:
        st.markdown('<h2 class="section">🎭 有趣的玩意</h2>', unsafe_allow_html=True)
        st.caption(
            "专业归专业，好玩归好玩。这里都是真实收录、确实有点意思的 skill——"
            "标签是调味，用途和风险证据照常摆出来，不含糊。"
        )
        fun_rows = sorted_by_hot([r for r in rows if str(r["id"]) in fun_tags])
        cards = []
        for i, r in enumerate(fun_rows, 1):
            grade, gcls = content_grade(len((r.get("content") or "")))
            risk = r.get("risk_level") or "low"
            rcls = "tag-risk" if risk == "high" else "tag-ok"
            plain, need, avoid = usage_of(r["id"])
            badge, why = fun_of(r["id"], fun_tags)
            cards.append(
                f'<div class="card">'
                f'{rank_badge(i)} <b style="font-size:16px;">{r.get("name")}</b>'
                f'<span class="tag tag-fun" style="margin-left:10px;">{badge}</span>'
                f'<span class="muted" style="margin-left:10px;">{r.get("repo_full_name")} · ⭐ {r.get("stars") or 0:,}</span>'
                f'<div class="fun-why">😏 {why}</div>'
                f'<div style="font-size:14px; color:#111827; margin-top:10px; line-height:1.6;">'
                f'🎯 {plain}</div>'
                f'<div style="font-size:12.5px; color:#047857; margin-top:6px;">✅ {need}</div>'
                f'<div style="font-size:12.5px; color:#b91c1c; margin-top:3px;">⏭️ {avoid}</div>'
                f'<div style="margin-top:10px;">'
                f'<span class="tag">{r.get("category") or "其他"}</span>'
                f'<span class="tag {gcls}">{grade}</span>'
                f'<span class="tag {rcls}">风险 {risk}</span>'
                f"</div></div>"
            )
        st.markdown("".join(cards), unsafe_allow_html=True)
        st.caption("搞怪的是名字和场景，正经的是数据：用途、完整度、风险证据一样不少。")

# ================= 搜索筛选 =================
elif "搜索筛选" in page:
    st.markdown("## 搜索与筛选")
    st.caption("不知道技能叫什么？直接说你想干啥，比如「写论文」「做表格」「审代码」「生成图片」。")

    # 场景快捷入口：选中后作为搜索词，客户不用记技能名
    SCENE_PRESETS = {
        "自定义 / 不预设": "",
        "📝 写论文 / 毕业论文": "论文",
        "📊 做 Excel / 表格": "表格",
        "📑 做 PPT / 幻灯片": "幻灯片",
        "🔍 审代码 / 查 bug": "代码",
        "🧪 写测试": "测试",
        "🖼️ 生成图片 / 海报": "图片",
        "📄 处理 PDF": "pdf",
        "🔒 安全审查": "安全",
        "📧 发邮件 / 邮箱": "邮箱",
        "💼 求职 / 简历": "简历",
        "🤖 接第三方工具": "自动化",
        "🎭 有趣的玩意（好玩的都在这）": "__FUN__",
    }
    scene = st.selectbox("按用途快速找（选一个，下面会自动带出结果）", list(SCENE_PRESETS))
    scene_word = SCENE_PRESETS[scene]
    keyword_input = st.text_input(
        "或者自己搜（技能名、用途、仓库都行，多个词用空格）",
    )
    fun_scene = scene_word == "__FUN__"
    keyword = ("" if fun_scene else scene_word or keyword_input).strip().lower()
    if fun_scene:
        st.info("已切到「🎭 有趣的玩意」：只看带趣味标签的技能，下面每条都配了一句吐槽。")
    elif scene_word:
        st.info(f"已按场景「{scene}」筛选，关键词：`{scene_word}`。想换别的场景，改上面的下拉即可。")

    col1, col2, col3 = st.columns(3)
    with col1:
        selected_category = st.selectbox("类别", ["全部"] + categories)
    with col2:
        risk_filter = st.selectbox("风险等级", ["全部", "low", "medium", "high"])
    with col3:
        sort_mode = st.selectbox("排序", ["热度优先", "最近更新", "质量优先"])
    fc1, fc2 = st.columns(2)
    with fc1:
        chinese_only = st.checkbox("只看中文友好")
    with fc2:
        fun_only = st.checkbox(
            "🎭 只看有趣的玩意",
            value=True if fun_scene else False,
            disabled=fun_scene,
        )

    filtered = []
    for r in rows:
        plain, need, avoid = usage_of(r["id"])
        haystack = " ".join([
            str(r.get("name") or ""),
            str(r.get("description") or ""),
            str(r.get("repo_full_name") or ""),
            plain, need, avoid,
        ]).lower()
        # 场景词支持同义词命中（客户说的话 != 技能里写的词）
        SYNONYMS = {
            "表格": ["表格", "excel", "xlsx", "spreadsheet"],
            "幻灯片": ["幻灯片", "ppt", "演示", "presentation"],
            "代码": ["代码", "审", "debug", "调试", "review"],
            "图片": ["图片", "海报", "画图", "image", "poster"],
            "邮箱": ["邮箱", "邮件", "email", "mail"],
            "简历": ["简历", "求职", "resume", "招聘"],
            "自动化": ["自动化", "automate", "automation", "mcp"],
            "论文": ["论文", "paper", "thesis", "文献"],
            "测试": ["测试", "test", "tdd"],
            "安全": ["安全", "security", "审计", "audit"],
            "pdf": ["pdf", "转 pdf"],
        }
        terms = [t for t in keyword.split() if t]
        def hit(term):
            if term in haystack:
                return True
            return any(syn in haystack for syn in SYNONYMS.get(term, []))
        if terms and not all(hit(t) for t in terms):
            continue
        if selected_category != "全部" and (r.get("category") or "其他") != selected_category:
            continue
        if risk_filter != "全部" and r.get("risk_level") != risk_filter:
            continue
        if chinese_only and not r.get("chinese_friendly"):
            continue
        if fun_only and str(r["id"]) not in fun_tags:
            continue
        filtered.append(r)

    if sort_mode == "最近更新":
        filtered.sort(key=lambda r: short_date(r.get("pushed_at")), reverse=True)
    elif sort_mode == "质量优先":
        filtered.sort(key=lambda r: (r.get("quality_score") or 0, r.get("popularity_score") or 0), reverse=True)
    else:
        filtered = sorted_by_hot(filtered)

    st.caption(f"命中 {len(filtered)} 个技能，按热度显示前 30 个")
    cards = []
    for r in filtered[:30]:
        plain, need, avoid = usage_of(r["id"])
        grade, gcls = content_grade(len((r.get("content") or "")))
        risk = r.get("risk_level") or "low"
        rcls = "tag-risk" if risk == "high" else "tag-ok"
        zh = '<span class="tag tag-zh">中文友好</span>' if r.get("chinese_friendly") else ""
        badge, why = fun_of(r["id"], fun_tags)
        fun_html = (
            f'<span class="tag tag-fun">{badge}</span><div class="fun-why">😏 {why}</div>'
            if badge else ""
        )
        cards.append(
            f'<div class="card">'
            f'<b style="font-size:16px;">{r.get("name")}</b>'
            f'<span class="muted" style="margin-left:10px;">{r.get("repo_full_name")} · ⭐ {r.get("stars") or 0:,}</span>'
            f'{fun_html}'
            f'<div style="font-size:14px; color:#111827; margin-top:10px; line-height:1.6;">🎯 {plain}</div>'
            f'<div style="font-size:12.5px; color:#047857; margin-top:6px;">✅ {need}</div>'
            f'<div style="font-size:12.5px; color:#b91c1c; margin-top:3px;">⏭️ {avoid}</div>'
            f'<div style="margin-top:10px;">'
            f'<span class="tag">{r.get("category") or "其他"}</span>'
            f'<span class="tag {gcls}">{grade}</span>{zh}'
            f'<span class="tag {rcls}">风险 {risk}</span>'
            f"</div></div>"
        )
    if cards:
        st.markdown("".join(cards), unsafe_allow_html=True)
    else:
        st.info("没命中。换个说法试试，或把场景切到「自定义」自己搜。")
    if filtered:
        st.caption("💡 想让 AI 帮你挑？看「📦 怎么安装使用」页，复制一句话发过去即可。")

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
            + (
                f'<span class="tag tag-fun">{fun_of(skill["id"], fun_tags)[0]}</span>'
                if str(skill["id"]) in fun_tags else ""
            )
            + f"</div></div>",
            unsafe_allow_html=True,
        )
        if str(skill["id"]) in fun_tags:
            st.markdown(
                f'<div class="fun-why">😏 {fun_of(skill["id"], fun_tags)[1]}</div>',
                unsafe_allow_html=True,
            )

        # 用途是逐条人工提炼的中文大白话，不甩"作者没写"
        plain, need, avoid = usage_of(skill["id"])
        with st.container(border=True):
            st.markdown("### 🎯 它能帮你干什么")
            st.markdown(f"**{plain}**")
            st.markdown(f"**✅ 什么时候用**：{need}")
            st.markdown(f"**⏭️ 什么时候别用**：{avoid}")
            st.markdown(f"**🗣️ 照着它对 AI 说**：`帮我用 {skill.get('name')}：{plain.rstrip('。')}`")
            st.caption("以上用途由技能说明提纯、中文整理，便于快速判断；细节请点开下方源文件核对。")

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

# ================= 场景套餐 =================
elif "场景套餐" in page:
    st.markdown('<h2 class="section">🧩 场景套餐：按你要干的事，一次给一组</h2>', unsafe_allow_html=True)
    st.caption(
        "不是让你一个个翻技能，而是按真实任务把能搭伙用的 skill 配成一组。"
        "每组都从真实收录里挑，点技能名可跳到搜索页继续看详情。"
    )

    BUNDLES = [
        ("📝 写一份长报告 / 论文", ["research", "paper", "写作", "总结", "摘要", "pdf", "citation", "文献"],
         "查资料 → 提炼要点 → 写成稿 → 转成 PDF 交付"),
        ("📊 做一次数据汇报", ["excel", "xlsx", "数据分析", "chart", "pptx", "presentation", "可视化"],
         "整理表格 → 算指标 → 画图 → 出幻灯片"),
        ("🐛 接手一个陌生代码库", ["code review", "审查", "git", "测试", "debug", "重构", "文档"],
         "看懂仓库 → 审代码 → 补测试 → 写文档"),
        ("🚀 把项目部署上线", ["docker", "kubernetes", "部署", "ci/cd", "devops", "运维"],
         "容器化 → 配 CI/CD → 上云 → 监控"),
        ("💼 准备求职材料", ["resume", "简历", "interview", "面试", "career", "岗位"],
         "改简历 → 模拟面试 → 分析岗位 → 定策略"),
        ("🕷️ 批量采集网页数据", ["爬虫", "scraper", "crawler", "抓取", "采集", "反爬"],
         "抓页面 → 提取字段 → 清洗 → 入库"),
        ("🤖 给 AI 接外部工具", ["mcp", "api", "integration", "接入", "自动化", "workflow"],
         "连 MCP → 接 API → 串自动化流程"),
        ("🎭 整点有意思的", [], "先看趣味标签，再决定要不要装"),
    ]

    def bundle_skills(words, limit=4):
        if not words:
            tagged = [r for r in rows if fun_of(r["id"], fun_tags)]
            return sorted_by_hot(tagged)[:limit]
        pool = []
        for r in rows:
            hay = " ".join(
                str(r.get(k) or "")
                for k in ("name", "description", "plain_summary", "category", "repo_full_name")
            ).lower()
            if any(w.lower() in hay for w in words):
                pool.append(r)
        return sorted_by_hot(pool)[:limit]

    cards = []
    for title, words, flow in BUNDLES:
        picks = bundle_skills(words)
        items = []
        for r in picks:
            plain, _need, _avoid = usage_of(r["id"])
            badge_text, _why = fun_of(r["id"], fun_tags)
            badge = f'<span class="tag tag-fun">{badge_text}</span>' if badge_text else ""
            items.append(
                f'<div style="padding:8px 0; border-top:1px solid #e5e7eb;">'
                f'<b>{r.get("name")}</b> {badge} '
                f'<span class="muted">⭐ {r.get("stars") or 0:,} · {r.get("content_grade")}</span>'
                f'<div style="font-size:12.5px;color:#374151;margin-top:3px;">{plain[:72]}</div>'
                f"</div>"
            )
        cards.append(
            f'<div class="card"><h3 style="margin-top:0;">{title}</h3>'
            f'<div class="muted" style="font-size:12.5px;">{flow}</div>'
            f'<div style="margin-top:8px;">{"".join(items) if items else "这组还在整理中"}</div>'
            f"</div>"
        )
    st.markdown('<div class="grid">' + "".join(cards) + "</div>", unsafe_allow_html=True)
    st.info("💡 想看更多同场景技能？去「搜索筛选」按用途找，或直接把技能名发给你的 AI 让它查证。")

# ================= 仓库视角 =================
elif "仓库视角" in page:
    st.markdown('<h2 class="section">📚 仓库视角：哪些仓库在成批做 skill</h2>', unsafe_allow_html=True)
    st.caption(
        "同一个仓库往往有一整套技能，比单个 skill 更值得关注。"
        "Star 为 0 表示这次快照没采到元数据，不代表仓库没人用。"
    )
    from collections import Counter

    by_repo = {}
    for r in rows:
        by_repo.setdefault(r.get("repo_full_name") or "(未知)", []).append(r)
    ranked = sorted(by_repo.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:25]
    repo_names = [f"{name}（{len(items)} 个）" for name, items in ranked]
    picked = st.selectbox("选一个仓库看它的技能", repo_names)
    idx = repo_names.index(picked)
    repo_name, repo_items = ranked[idx]
    head = repo_items[0]
    st.markdown(
        f'<div class="card"><h3 style="margin-top:0;">{repo_name}</h3>'
        f'<div class="muted">收录技能 {len(repo_items)} 个 · ⭐ {head.get("stars") or 0:,} · '
        f'{head.get("language") or "语言未采集"}</div>'
        f'<div style="margin-top:8px;font-size:13px;">{head.get("source_url") or ""}</div></div>',
        unsafe_allow_html=True,
    )
    st.markdown("### 这个仓库里收录的技能")
    for r in sorted_by_hot(repo_items)[:30]:
        plain, need, avoid = usage_of(r["id"])
        badge_text, _why = fun_of(r["id"], fun_tags)
        badge = f'<span class="tag tag-fun">{badge_text}</span>' if badge_text else ""
        risk = r.get("risk_level") or "low"
        rcls = "tag-risk" if risk == "high" else "tag-ok"
        st.markdown(
            f'<div class="card" style="padding:12px 16px;">'
            f'<b>{r.get("name")}</b> {badge} '
            f'<span class="tag">{r.get("content_grade")}</span>'
            f'<span class="tag {rcls}">风险 {risk}</span>'
            f'<div style="font-size:13px;margin-top:6px;">🎯 {plain}</div>'
            f'<div style="font-size:12px;color:#047857;">✅ {need}</div>'
            f'<div style="font-size:12px;color:#b91c1c;">⏭️ {avoid}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )

# ================= 安装使用 =================
elif "安装使用" in page:
    st.markdown("## 📦 怎么安装、怎么使用（傻瓜版）")
    st.markdown(
        '<div class="card">'
        '<h3 style="margin-top:0;">先说人话：这是什么？</h3>'
        "<p>AI 可以直接告诉你该装什么 skill，但它也会瞎编。这个工具是 AI 背后的「验货章 + 事实底座」："
        "你不用懂 GitHub、不用懂英文 README，只要把一句话发给你的 AI，"
        "它查我们的真实快照，用大白话告诉你：这个技能干啥、你要不要、怎么装、"
        "有没有坑——<b>每条结论都能点开证据自己核对</b>。</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    st.markdown("### 第 1 步：安装这个「验货章」")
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
