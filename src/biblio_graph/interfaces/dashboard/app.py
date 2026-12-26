import os
from urllib.parse import quote

import httpx
import plotly.graph_objects as go
import streamlit as st

API_URL = os.environ.get("BIBLIO_API_URL", "http://127.0.0.1:8000").rstrip("/")
ANALYTICS = "/api/v1/analytics"
WORKS = "/api/v1/catalog/works"


@st.cache_data(ttl=60, show_spinner=False)
def fetch(path: str, params: dict[str, str | int] | None = None):
    response = httpx.get(f"{API_URL}{path}", params=params, timeout=15)
    response.raise_for_status()
    return response.json()


def bar_chart(labels, counts, *, x_title: str, y_title: str, horizontal: bool = False):
    bar = (
        go.Bar(x=counts, y=labels, orientation="h")
        if horizontal else go.Bar(x=labels, y=counts)
    )
    bar.update(marker_color="#0f766e")
    figure = go.Figure(bar)
    figure.update_layout(
        xaxis_title=x_title, yaxis_title=y_title,
        margin=dict(l=12, r=16, t=12, b=16),
    )
    if horizontal:
        figure.update_yaxes(autorange="reversed")
    st.plotly_chart(figure)


def catalog_overview():
    data = fetch(f"{ANALYTICS}/catalog-overview")
    for column, (label, field) in zip(st.columns(4), (
        ("作品", "work_count"), ("版本", "edition_count"),
        ("作者", "author_count"), ("出版社", "publisher_count"),
    )):
        column.metric(label, f"{data[field]:,}")

    st.subheader("每部作品的版本数")
    buckets = data["editions_per_work"]
    bar_chart(
        ["0", "1", "2–5", "6+"],
        [buckets[key] for key in (
            "without_editions", "one_edition", "two_to_five_editions", "six_or_more_editions",
        )],
        x_title="每部作品的版本数", y_title="作品数",
    )


def publication_trend():
    data = fetch(f"{ANALYTICS}/publication-trend")
    missing, unparseable = st.columns(2)
    missing.metric("出版日期缺失", f"{data['missing_date_count']:,}")
    unparseable.metric("出版日期无法解析", f"{data['unparseable_date_count']:,}")
    entries = data["editions_by_year"]
    if not entries:
        st.info("当前目录没有可按年份统计的版本。")
        return

    first, last = entries[0]["year"], entries[-1]["year"]
    start, end = (first, last)
    if first < last:
        start, end = st.slider("出版年份", first, last, (first, last))
    selected = [entry for entry in entries if start <= entry["year"] <= end]
    if not selected:
        st.info("所选年份范围内没有记录。")
        return

    figure = go.Figure(go.Scatter(
        x=[entry["year"] for entry in selected],
        y=[entry["edition_count"] for entry in selected],
        mode="lines+markers",
        line=dict(color="#0f766e"),
    ))
    figure.update_layout(
        xaxis_title="出版年份", yaxis_title="版本数",
        margin=dict(l=12, r=16, t=12, b=16),
    )
    st.plotly_chart(figure)


def language_distribution(data):
    for column, (label, field) in zip(st.columns(3), (
        ("语言未确定 · und", "undetermined_count"),
        ("多种语言 · mul", "multiple_languages_count"),
        ("无对应语言记录", "missing_count"),
    )):
        column.metric(label, f"{data[field]:,}")
    languages = data["languages"]
    if not languages:
        st.info("当前目录没有可展示的具体语言代码。")
        return
    bar_chart(
        [row["language_code"] for row in languages],
        [row["edition_count"] for row in languages],
        x_title="版本数", y_title="语言代码", horizontal=True,
    )


def languages_and_translation():
    data = fetch(f"{ANALYTICS}/languages")
    publication, source = st.tabs(["出版语言前 10 名", "翻译来源语言"])
    with publication:
        language_distribution(data["publication"])
    with source:
        st.caption("无来源语言记录的版本也可能是译本。")
        language_distribution(data["translation_source"])
        if data["translation_source"]["languages"]:
            st.dataframe(
                [{"语言代码": row["language_code"], "版本数": row["edition_count"]}
                 for row in data["translation_source"]["languages"]],
                hide_index=True,
            )


def subjects_and_authors():
    subjects = fetch(f"{ANALYTICS}/subjects")
    if not subjects:
        st.info("当前目录没有可展示的作品主题。")
        return

    bar_chart(
        [row["name"] for row in subjects],
        [row["work_count"] for row in subjects],
        x_title="作品数", y_title="主题", horizontal=True,
    )
    labels = {row["subject_key"]: row["name"] for row in subjects}
    subject_key = st.selectbox("按主题查看作者排行", list(labels), format_func=labels.__getitem__)
    authors = fetch(f"{ANALYTICS}/subjects/{quote(subject_key, safe='')}/authors")
    if authors:
        st.dataframe(
            [{"作者": row["name"], "作品数": row["work_count"]} for row in authors],
            hide_index=True,
        )
    else:
        st.info("这个主题的作品没有作者记录。")


def work_search():
    with st.form("work_search"):
        text = st.text_input("作品标题或 Open Library Key")
        submitted = st.form_submit_button("搜索")
    if submitted:
        st.session_state.work_query = text.strip()
        st.session_state.work_page = 1
        if not st.session_state.work_query:
            st.info("请输入标题或作品 Key。")

    query = st.session_state.get("work_query")
    if not query:
        return
    page = st.session_state.work_page
    data = fetch(WORKS, {"q": query, "page": page, "page_size": 20})
    previous, indicator, following = st.columns(3)
    if previous.button("上一页", disabled=page == 1):
        st.session_state.work_page -= 1
        st.rerun()
    indicator.write(f"第 {page} 页")
    if following.button("下一页", disabled=not data["has_next"]):
        st.session_state.work_page += 1
        st.rerun()

    if not data["works"]:
        st.info("没有匹配的作品。")
        return
    labels = {row["id"]["value"]: row["title"] for row in data["works"]}
    work_id = st.selectbox(
        "选择作品", list(labels), index=None, placeholder="从搜索结果中选择",
        format_func=lambda key: f"{labels[key]} · {key}",
    )
    if work_id is None:
        return
    data = fetch(f"{WORKS}/{quote(work_id.rsplit('/', 1)[-1], safe='')}")
    bibliography = data["bibliography"]
    coverage = data["language_coverage"]
    st.subheader(bibliography["work"]["title"])
    names = "、".join(author["name"] for author in bibliography["authors"])
    st.write(f"作者：{names or '无记录'}")
    for column, (label, field) in zip(st.columns(3), (
        ("关联版本", "edition_count"), ("出版语言代码数", "language_count"),
        ("语言缺失的版本", "editions_without_language"),
    )):
        column.metric(label, f"{coverage[field]:,}")
    if coverage["language_codes"]:
        st.write("出版语言代码：" + "、".join(coverage["language_codes"]))
    if bibliography["editions"]:
        st.dataframe(
            [{
                "版本 Key": row["id"]["value"], "版本标题": row["title"],
                "出版日期": row["publish_date"], "出版社": "、".join(row["publishers"]),
                "ISBN": "、".join(row["isbns"]),
            } for row in bibliography["editions"]],
            hide_index=True,
        )
    else:
        st.info("这部作品没有关联版本。")


PAGES = {
    "馆藏总览": catalog_overview,
    "出版趋势": publication_trend,
    "语言与翻译": languages_and_translation,
    "主题与作者": subjects_and_authors,
    "作品检索": work_search,
}


def main():
    st.set_page_config(page_title="BiblioGraph", layout="wide")
    st.sidebar.title("BiblioGraph")
    page = st.sidebar.radio("分析场景", list(PAGES))
    st.title(page)
    st.caption("数据范围：已导入的 Open Library 静态样本。")
    try:
        PAGES[page]()
    except httpx.HTTPStatusError as error:
        if error.response.status_code == 404:
            st.warning("这条记录已不存在，请重新查询。")
        else:
            st.error(f"查询失败（HTTP {error.response.status_code}），请稍后重试。")
    except httpx.RequestError:
        st.error("无法连接 BiblioGraph API，请检查后端是否已启动。")


if __name__ == "__main__":
    main()
