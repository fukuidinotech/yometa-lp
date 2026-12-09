# Yometa（よめた！）LP

作成日: 2026-12-09

iOS アプリ「よめた！」の公開サイト。**この repo は public 前提**（`fukuidinotech/yometa-lp`・GitHub Pages）。

## 状態
骨格だけ。ページはまだ無い。

- プライバシーポリシー・利用規約は `/reviewing-legal` を通してから書く
  （子ども向け・マイクを使う・月額課金。文面を先に置かない）
- 紹介ページの文言は `/marketing-growth` が決める

## 作り（`~/work/apps/CLAUDE.md`「LP の作り」が正本）
```
yometa-lp/
├ index.html …            ← en
├ ja/ de/ fr/ es/ ko/ zh-Hans/ zh-Hant/   ← 各言語（同じファイル名）
├ style.css images/       ← 全言語で共有
└ tools/i18n.py           ← 共通部分（canonical / hreflang / ヘッダー / フッター）の正本
```
- 文章の正本は日本語。日本語以外の法務ページには「相違があれば日本語版が優先」の注記を置く
- ページに JS を置かない
- 言語を足す／減らすときは3か所を同時に直す: `tools/i18n.py` の `LANGS` ／ アプリの `SiteLinks.swift` ／
  `yometa-app/fastlane/metadata/<locale>/marketing_url.txt`（と `support_url.txt`）

## 載せてよいもの
- 公開名義は `Toru Fukui`、連絡先は `fukuidinotech@gmail.com` だけ
- 個人のメールアドレス・電話番号・住所、API キー、内部の資料（企画・収益・チケット）は載せない
- コミット前に `../yometa-app/scripts/secret-scan.sh --all`
