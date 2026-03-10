# AIが読むREADME規程

作成日: 2026-03-09  
目的: Git運用のある開発現場で、AIが最初に読むべき入口文書を標準化する

## 1. 先に結論

Gitで開発を回すなら、`AIが読むべきREADME` は必須である。

この文書では、その正体を次のように定義する。

- 人間向けREADMEとは別に置く
- repo root に置く
- ファイル名は原則 `AGENTS.md` にする

つまり、開発repoでは

`AIが読むべきREADME = repo root の AGENTS.md`

を基本にする。

## 2. なぜ必要か

AIは、何も書かれていないrepoでは、毎回その場の推測で動く。

それでは、

- 命名規則がぶれる
- テストの流れがぶれる
- やってはいけないことが守られない
- 原本文書を見ずに進めてしまう
- 台帳更新が抜ける

という問題が起きる。

だから、AIが最初に読むべき入口を固定する必要がある。

## 3. 人間向けREADMEとの違い

| 文書 | 読者 | 目的 |
|---|---|---|
| README.md | 人間 | 概要、起動方法、背景説明 |
| AGENTS.md | AI | どう動くか、何を守るか、どこを見るか |

README.md は「このrepoは何か」を説明する。  
AGENTS.md は「このrepoでAIはどう働くか」を説明する。

## 4. なぜ `AGENTS.md` を標準にするか

現状、ツールごとに文脈ファイル名が分かれている。

- Codex系: `AGENTS.md`
- Claude Code: `CLAUDE.md`
- Gemini CLI: `GEMINI.md`
- Cursor: `AGENTS.md` や `CLAUDE.md` を読む

その中で `AGENTS.md` を標準にすると、いちばん道具に依存しにくい。

だから、このプロジェクト群では `AGENTS.md` を共通の入口とする。

## 5. 互換方針

repo root には次を置く。

1. `AGENTS.md`
2. 必要なら `CLAUDE.md`
3. 必要なら `GEMINI.md`

ただし、原本は `AGENTS.md` にする。

つまり:

- 書き換える本体は `AGENTS.md`
- 他は互換のための薄い入口

### 5-1. 全部を最初から置かなくてよい

テンプレートでは、互換用ファイルをそろえておいてよい。

ただし、実案件では
`実際に使うAIだけ` 置けばよい。

例:

- Codex と Claude を使うなら `AGENTS.md` と `CLAUDE.md`
- Gemini も使うなら `GEMINI.md` も追加

### 5-2. 役目は分ける

- `AGENTS.md`: 原本
- `CLAUDE.md`: Claude向けの薄い入口
- `GEMINI.md`: Gemini向けの薄い入口

つまり、`原本は1つ、入口は必要な分だけ` が原則である。

## 6. AGENTS.md に必ず書くこと

最低限、次は必須である。

### 6-1. 何のrepoか

- プロジェクト概要
- 何を作っているか

### 6-2. AIが最初に見るべきもの

- 統合管理台帳
- 要件定義書
- 仕様書
- 設計書
- UI設計書
- 台帳類

### 6-3. やってよいこと / だめなこと

- 何を自動で進めてよいか
- 何は人間承認が必要か

### 6-4. 命名規則

- project_id
- ticket_id
- branch_name
- worktree_path
- commit
- document_id

### 6-5. 開発の流れ

- 何を見て始めるか
- どう実装するか
- どこで記録するか
- どこで止まるか

### 6-6. 記録ルール

- progress
- decisions
- blockers
- handoffs
- communications
- document_register

### 6-7. 人に伝わる文体

- 分かりやすい日本語で書く
- 人間が読んでも意味が分かるように書く
- PR、commit、台帳の要約も同じ方針にする

### 6-8. 必須コマンド

- install
- test
- lint
- build

## 7. AGENTS.md は長くしすぎない

AIが読むべきREADMEは重要だが、何でも全部そこへ詰め込むのは悪い。

AGENTS.md は入口にする。

細かい内容は次へ飛ばす。

- `@README.md`
- `@docs/...`
- `@ledger/...`
- `@policies/...`

## 8. AIが最初にやること

AIは作業を始める前に、必ず次の順で読む。

1. `AGENTS.md`
2. 統合管理台帳
3. 自分のticket
4. 関連document_id の原本
5. 台帳と承認条件
6. branch / worktree の使い方

## 9. updateルール

AGENTS.md を更新する条件:

- 命名規則が変わった
- 開発フローが変わった
- 承認境界が変わった
- 必須コマンドが変わった
- 原本の置き場所が変わった

更新したら、次も更新する。

- document_register
- progress
- sources

## 10. 一文でまとめる

`AGENTS.md を原本にして、必要なAIだけ互換入口を足すのが、いちばんぶれにくい。`
