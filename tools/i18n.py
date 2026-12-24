#!/usr/bin/env python3
"""yometa-lp の共通部分（head の alternate・言語切替・フッター・更新日）を
全言語ぶん書き戻す。

各 HTML は次の3つの目印を持つ。目印のあいだはこのスクリプトが上書きするので、
手で書かない。目印の外（title / description / og / 本文）だけを手で書く。

    <!--chrome:alt-->  ... <!--/chrome:alt-->    canonical / hreflang / フォント / css
    <!--chrome:lang--> ... <!--/chrome:lang-->   言語切替（JS を使わないただのリンク）
    <!--chrome:foot--> ... <!--/chrome:foot-->   フッター

日本語以外の法務ページには、本文の先頭に `<p class="i18n-note">`（相違があれば日本語版が優先）を手で置く。

法務ページの更新日は `<p class="updated" data-updated="YYYY-MM-DD">` の日付から
言語ごとの書き方で埋める。**日付を直すのは1か所だけ**でよい。

使い方: python3 tools/i18n.py        （全ファイルを書き戻す）
        python3 tools/i18n.py --check（差分が出るなら異常終了）
"""
from __future__ import annotations

import hashlib
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://fukuidinotech.github.io/yometa-lp/"

# en は repo 直下、ほかは同名のサブディレクトリ（~/work/apps/CLAUDE.md「LP の作り」）。
# 言語を足す／減らすときは、アプリの SiteLinks（AppModel.swift）と fastlane/metadata の URL も同時に直す
PAGES = ["index.html", "privacy.html", "terms.html"]
LEGAL = ["privacy.html", "terms.html"]
CONTACT = "fukuidinotech@gmail.com"

LANGS = {
    "en": {
        "dir": "", "native": "English", "pick": "Choose a language",
        "app": "Yometa", "tagline": "note reading practice on a real piano (iOS)",
        "index.html": "Home", "privacy.html": "Privacy Policy", "terms.html": "Terms of Use",
        "contact": "Contact",
        "updated": "Last updated", "date": "{month} {d}, {y}",
    },
    "ja": {
        "dir": "ja", "native": "日本語", "pick": "言語を選ぶ",
        "app": "よめた！", "tagline": "ピアノで弾いて覚える、子どもの音符読み練習（iOS）",
        "index.html": "ホーム", "privacy.html": "プライバシーポリシー", "terms.html": "利用規約",
        "contact": "お問い合わせ",
        "updated": "最終更新日", "date": "{y}年{m}月{d}日",
    },
    "de": {
        "dir": "de", "native": "Deutsch", "pick": "Sprache wählen",
        "app": "Yometa", "tagline": "Notenlesen üben am echten Klavier (iOS)",
        "index.html": "Start", "privacy.html": "Datenschutzerklärung", "terms.html": "Nutzungsbedingungen",
        "contact": "Kontakt",
        "updated": "Zuletzt aktualisiert", "date": "{d}. {month} {y}",
    },
    "fr": {
        "dir": "fr", "native": "Français", "pick": "Choisir une langue",
        "app": "Yometa", "tagline": "apprendre à lire les notes sur un vrai piano (iOS)",
        "index.html": "Accueil", "privacy.html": "Politique de confidentialité", "terms.html": "Conditions d’utilisation",
        "contact": "Contact",
        "updated": "Dernière mise à jour ", "date": "{d} {month} {y}",
    },
    "es": {
        "dir": "es", "native": "Español", "pick": "Elegir idioma",
        "app": "Yometa", "tagline": "practicar la lectura de notas en un piano de verdad (iOS)",
        "index.html": "Inicio", "privacy.html": "Política de privacidad", "terms.html": "Condiciones de uso",
        "contact": "Contacto",
        "updated": "Última actualización", "date": "{d} de {month} de {y}",
    },
    "ko": {
        "dir": "ko", "native": "한국어", "pick": "언어 선택",
        "app": "Yometa", "tagline": "진짜 피아노로 치며 익히는 아이의 악보 읽기 연습 (iOS)",
        "index.html": "홈", "privacy.html": "개인정보 처리방침", "terms.html": "이용약관",
        "contact": "문의하기",
        "updated": "최종 수정일", "date": "{y}년 {m}월 {d}일",
    },
    "zh-Hans": {
        "dir": "zh-Hans", "native": "简体中文", "pick": "选择语言",
        "app": "Yometa", "tagline": "在真钢琴上弹奏，学会识读音符（iOS）",
        "index.html": "首页", "privacy.html": "隐私政策", "terms.html": "使用条款",
        "contact": "联系我们",
        "updated": "最后更新", "date": "{y}年{m}月{d}日",
    },
    "zh-Hant": {
        "dir": "zh-Hant", "native": "繁體中文", "pick": "選擇語言",
        "app": "Yometa", "tagline": "在真鋼琴上彈奏，學會識讀音符（iOS）",
        "index.html": "首頁", "privacy.html": "隱私權政策", "terms.html": "使用條款",
        "contact": "聯絡我們",
        "updated": "最後更新日期", "date": "{y}年{m}月{d}日",
    },
}

# 月の名前が要る言語だけ持つ（ja / zh / ko は数字で書く）
MONTHS = {
    "en": ["", "January", "February", "March", "April", "May", "June",
           "July", "August", "September", "October", "November", "December"],    "de": ["", "Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"],
    "fr": ["", "janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
    "es": ["", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
}


def url_for(lang: str, page: str) -> str:
    d = LANGS[lang]["dir"]
    return BASE + (f"{d}/{page}" if d else page)


def rel(from_lang: str, to_lang: str, page: str) -> str:
    src, dst = LANGS[from_lang]["dir"], LANGS[to_lang]["dir"]
    if src == dst:
        return page
    up = "../" if src else ""
    return f"{up}{dst}/{page}" if dst else f"{up}{page}"


def asset(lang: str, name: str) -> str:
    """css と images は repo 直下に1つだけ置く"""
    return f"../{name}" if LANGS[lang]["dir"] else name


_versions: dict[str, str] = {}


def css_version(name: str) -> str:
    """css の中身から作る短い印。**手で上げない。**

    HTML と CSS は別々にキャッシュされる。GitHub Pages は両方に `max-age=600` を
    付けるので、CSS を変えた直後は「新しい HTML ＋ 古い CSS」で見る人が出る。
    URL に中身の印を入れておけば、直した時点で URL も変わるので必ず取り直しになる。
    """
    if name not in _versions:
        _versions[name] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()[:8]
    return _versions[name]


def date_text(lang: str, iso: str) -> str:
    y, m, d = (int(v) for v in iso.split("-"))
    cfg = LANGS[lang]
    month = MONTHS[lang][m] if "{month}" in cfg["date"] else ""
    # 中国語は全角のコロン
    sep = "：" if lang.startswith("zh") else ": "
    return f'{cfg["updated"]}{sep}' + cfg["date"].format(y=y, m=m, d=d, month=month)


def share_tags(lang: str, page: str) -> list[str]:
    """SNS で共有されたときの題名・説明・画像。

    題名と説明は**そのページの `<title>` と description から作る**（二重に書かない）。
    ページに手書きの og: があれば、それを残して足さない。画像は ja と、それ以外（英語）の2枚。
    元と撮り直し方は ~/work/apps/tools/ogp/（この repo の外）
    """
    text = (ROOT / LANGS[lang]["dir"] / page).read_text(encoding="utf-8")
    head = re.sub(r"<!--chrome:alt-->.*?<!--/chrome:alt-->", "", text.split("</head>")[0], flags=re.S)
    title = re.search(r"<title>(.*?)</title>", head, re.S)
    about = re.search(r'<meta name="description" content="([^"]*)"', head)
    image = f'{BASE}og-{"ja" if lang == "ja" else "en"}.png'
    tags = [("property", "og:type", "website"), ("property", "og:url", url_for(lang, page))]
    if title:
        tags.append(("property", "og:title", title.group(1).strip().replace('"', "&quot;")))
    if about:
        tags.append(("property", "og:description", about.group(1)))
    tags += [("property", "og:image", image), ("property", "og:image:width", "1200"),
             ("property", "og:image:height", "630"), ("name", "twitter:card", "summary_large_image")]
    return [f'<meta {kind}="{name}" content="{value}">' for kind, name, value in tags
            if f'{kind}="{name}"' not in head]


def block_alt(lang: str, page: str) -> str:
    lines = [f'<link rel="canonical" href="{url_for(lang, page)}">']
    for other in LANGS:
        lines.append(f'<link rel="alternate" hreflang="{other}" href="{url_for(other, page)}">')
    # 一致する言語が無い人には英語を出す
    lines.append(f'<link rel="alternate" hreflang="x-default" href="{url_for("en", page)}">')
    lines.append(f'<link rel="stylesheet" href="{asset(lang, "style.css")}?v={css_version("style.css")}">')
    # アプリのアイコンから作ったもの
    lines.append(f'<link rel="icon" href="{asset(lang, "favicon.ico")}" sizes="16x16 32x32 48x48">')
    lines.append(f'<link rel="icon" type="image/png" href="{asset(lang, "favicon.png")}" sizes="192x192">')
    lines.append(f'<link rel="apple-touch-icon" href="{asset(lang, "apple-touch-icon.png")}">')
    lines += share_tags(lang, page)
    return "\n".join(lines)


# **言語の自動振り分け（JS）は入れない。**
#
# 2026-09-20 に「1 URL ＋ JS で辞書を差し替え」から言語別サブディレクトリへ移した。
# 入口の振り分けは hreflang（block_alt）と言語切替（block_lang）に任せる。
# kakesu-lp で一度 JS の振り分けを入れて外した経緯がある（外から書ける値を遷移先に
# 使うので、検証を1つ落とすと外部 URL へ飛ばせる穴になる）。同じものを作り直さない。


def block_lang(lang: str, page: str) -> str:
    out = [f'<div class="langbar" role="navigation" aria-label="{LANGS[lang]["pick"]}">']
    for other, cfg in LANGS.items():
        cur = ' aria-current="true"' if other == lang else ""
        out.append(f'  <a lang="{other}" hreflang="{other}" '
                   f'href="{rel(lang, other, page)}"{cur}>{cfg["native"]}</a>')
    out.append('</div>')
    return "\n".join(out)


def block_foot(lang: str, page: str) -> str:
    cfg = LANGS[lang]
    out = ['<footer>']
    if page == "index.html":
        links = [f'<a href="{p}">{cfg[p]}</a>' for p in LEGAL]
        links.append(f'<a href="mailto:{CONTACT}">{cfg["contact"]}</a>')
        out.append('  <p>')
        out += [f'    {a}' for a in links]
        out.append('  </p>')
        out.append(f'  <p>{cfg["app"]} — {cfg["tagline"]}</p>')
    else:
        out.append(f'  <p><a href="index.html">{cfg["app"]}</a> — {cfg["tagline"]}</p>')
        others = " / ".join(f'<a href="{p}">{cfg[p]}</a>' for p in LEGAL if p != page)
        out.append(f'  <p>{others}</p>')
    out.append('  <p>&copy; 2026 Toru Fukui</p>')
    out.append('</footer>')
    return "\n".join(out)


BLOCKS = {"alt": block_alt, "lang": block_lang, "foot": block_foot}


def apply(text: str, lang: str, page: str) -> str:
    for key, fn in BLOCKS.items():
        pattern = re.compile(f"(<!--chrome:{key}-->).*?(<!--/chrome:{key}-->)", re.S)
        if not pattern.search(text):
            raise SystemExit(f"目印 chrome:{key} が無い: {lang}/{page}")
        text = pattern.sub(lambda m: f"{m.group(1)}\n{fn(lang, page)}\n{m.group(2)}", text)
    text = re.sub(r'(<p class="updated" data-updated="(\d{4}-\d{2}-\d{2})">).*?(</p>)',
                  lambda m: f"{m.group(1)}{date_text(lang, m.group(2))}{m.group(3)}", text, flags=re.S)
    text = re.sub(r'<html lang="[^"]*">', f'<html lang="{lang}">', text, count=1)
    return text


def sitemap() -> str:
    """Search Console に渡す一覧。URL は各ページの canonical と同じにする（転送ページは入れない）"""
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for lang in LANGS:
        for page in PAGES:
            out.append(f"  <url><loc>{url_for(lang, page)}</loc></url>")
    out.append("</urlset>")
    return "\n".join(out) + "\n"


def main() -> int:
    check = "--check" in sys.argv
    stale, missing = [], []
    for lang, cfg in LANGS.items():
        for page in PAGES:
            path = (ROOT / cfg["dir"] / page) if cfg["dir"] else (ROOT / page)
            if not path.exists():
                missing.append(str(path.relative_to(ROOT)))
                continue
            before = path.read_text(encoding="utf-8")
            after = apply(before, lang, page)
            if before != after:
                stale.append(str(path.relative_to(ROOT)))
                if not check:
                    path.write_text(after, encoding="utf-8")

    sm, want = ROOT / "sitemap.xml", sitemap()
    if not sm.exists() or sm.read_text(encoding="utf-8") != want:
        stale.append(sm.name)
        if not check:
            sm.write_text(want, encoding="utf-8")

    for name in missing:
        print(f"無い: {name}")
    for name in stale:
        print(("ずれ: " if check else "直した: ") + name)
    if check and (stale or missing):
        return 1
    if missing:
        return 1
    if not stale:
        print("共通部分は全ページ一致")
    return 0


if __name__ == "__main__":
    sys.exit(main())
