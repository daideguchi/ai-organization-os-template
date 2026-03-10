# AI組織ポータル

## 1. これは何か

これは、ローカルで小さく始める `AI組織ポータル` です。

起動ファイルを叩くと、
ブラウザでポータルが開きます。

今は、
`実ファイル -> SQLite -> runtime JSON -> 画面`
の順で表示しています。

## 2. 中の分かれ方

1. `10_技術データ/11_フロントエンド画面`
   人が見る画面です。
2. `10_技術データ/12_バックエンド実データ生成`
   実ファイルから SQLite と runtime JSON を作る場所です。
3. `20_起動`
   開く、止めるための起動ファイルです。
4. `30_見本データ`
   配布用の見本データと設定見本です。
5. `99_runtime`
   ローカルだけで使う実データです。

`30_見本データ/portal_runtime_config.template.json` は、
設定の見本です。

`99_runtime/portal_runtime_config.json` は、
ローカルの実ディレクトリを結びつける設定です。

`99_runtime/portal_runtime.sqlite3` と `99_runtime/portal_runtime.json` は、
ローカルの実データです。

テンプレートそのものとは分けて持ちます。

## 3. 使い方

1. `20_起動/ポータルを開く.command` を実行する
2. 必要なら `30_見本データ/portal_runtime_config.template.json` を見て `99_runtime/portal_runtime_config.json` を作る
3. 起動時に `10_技術データ/12_バックエンド実データ生成/build_portal_runtime.py` が走る
4. 実ファイルから `99_runtime/portal_runtime.sqlite3` と `99_runtime/portal_runtime.json` が再生成される
5. ブラウザで状態を見る

## 4. 何が見えるか

- 組織の全体状況
- DD 宛ての受信ボックス
- 今の運転モード
- 受付AI
- 進捗 meter
- AIメンバー一覧
- 重要メッセージ
- 注意アラート
- 各事業の本番フォルダ
- 各事業のディレクトリ構成
- この端末がどの組織か
- 役割ごとの起動入口
- 本部報告と handoff の入口
- 連携箱の状態
- やり取りタイムライン

## 5. 将来の拡張

今は SQLite を正本にしつつ、あとで次をつないでよい。

- 台帳
- Git
- Notion
- Gmail

## 6. 一文でまとめる

`まずは小さなローカルポータルを置いて、人間が今の状態を見やすくする。`
