# AGENTS.md

## 1. このrepoは何か

- project_id: PROJ-SAMPLE-001
- project_name: サンプル案件
- repoの目的: AI自走開発を試すための標準構成
- 人間責任者: human_owner
- オーケストレーターAI: orchestrator

## 2. AIは最初に何を見るか

作業前に必ず次を読む。

1. `management/master_register.csv`
2. `management/concurrency_control.yaml`
3. 自分の `ticket_id`
4. 関連する `document_id` の原本
5. `ledger/decisions.md`
6. `policies/approvals.yaml`
7. `worktrees/README.md`

## 3. このrepoで守ること

- 同じ原本を更新し続ける
- state が変わったら台帳を更新する
- blocker を放置しない
- 承認が必要な操作は勝手に進めない
- スコープ外の修正を広げない
- 書込み前に lock 状態を確認する
- schema系変更は schema_lock を取る

## 4. 命名規則

- project_id: `PROJ-{ORG}-{NNN}`
- ticket_id: `T-{NNN}`
- document_id: `{DOC_TYPE}-{ORG}-{NNN}`
- branch_name: `{type}/{project_id}-{ticket_id}-{short-slug}`
- worktree_path: `/ABS/PATH/TO/worktrees/{project_id}-{ticket_id}`
- commit: Conventional Commits + 分かりやすい日本語
- release_version: Semantic Versioning

## 5. 開発の標準フロー

1. 統合管理台帳を見る
2. lock 状態を確認する
3. 対象ticketを見る
4. branch と、必要なら worktree を確認する
5. 関連原本を読む
6. 書込み前に必要な lock を取る
7. 実装する
8. テストする
9. 記録を更新する
10. lock を外して review / qa へ渡す

## 6. 重要なファイル

- 統合管理台帳: `management/master_register.csv`
- 並行開発制御: `management/concurrency_control.yaml`
- worktree運用メモ: `worktrees/README.md`
- project_state: `state/project_state.yaml`
- milestones: `state/milestones.yaml`
- ticket: `tickets/`
- 原本文書: `documents/`
- progress台帳: `ledger/progress.md`
- decision台帳: `ledger/decisions.md`
- blocker台帳: `ledger/blockers.md`
- handoff台帳: `ledger/handoffs.md`
- communication台帳: `ledger/communications.md`
- 文書管理台帳: `ledger/document_register.md`
- 監査台帳: `ledger/audit.md`
- 改善台帳: `ledger/improvements.md`

## 7. 人間承認が必要なこと

- 予算変更
- 契約、法務判断
- 本番破壊系変更
- 顧客向け確定文面
- 重大な仕様変更

## 8. 記録ルール

- state変更時は `ledger/progress.md`
- 人間向け進捗報告は `ledger/progress_report.md`
- lock取得と解放は `ledger/lock_events.md`
- 判断時は `ledger/decisions.md`
- 詰まり時は `ledger/blockers.md`
- 引き継ぎ時は `ledger/handoffs.md`
- 人間との重要やり取りは `ledger/communications.md`
- 文書更新時は `ledger/document_register.md`

進捗報告では、必ず次を数字で書く。

- 全体進捗
- 現在マイルストーン進捗
- 現在ticket進捗
- 予定との差

人間向けには、できるだけ `meter` 形式で返す。

例:

- 設計整理: 60/100
- 実装準備: 80/100
- 中核実装: 45/100
- テスト: 20/100
- 文書反映: 70/100
- 開発 全体: 54/100

並行開発では、必ず次を守る。

- 読み込み作業は並行でよい
- 書込み作業は原則1つずつにする
- DBやAPIの変更は schema_lock を取る
- merge前に最新 base と schema の鮮度を確認する

## 9. 人に伝わる書き方

- README は分かりやすい日本語で書く
- PR は分かりやすい日本語で書く
- commit message は短く分かる日本語で書く
- 台帳の要約欄も分かりやすい日本語で書く

例:

- `feat: ユーザー検索を追加`
- `fix: 保存後に画面が固まる不具合を修正`

## 10. 最後に

README.md より先に、この AGENTS.md を読んで行動すること。
