# 現行ハーネスについて

この手動テンプレートは従来版を保全しています。新規利用は[現行ハーネスの使い方](../../docs/README.ja.md)を先に参照してください。YAMLやCSVは新しいJSON台帳と自動同期しません。

# AI自走開発のひな形

このフォルダは、どの導入先でもAI自走開発を始められるようにする雛形である。

## 使い方

1. このフォルダを案件名で複製する
2. `AGENTS.md` をその案件向けに直す
3. `management/master_register.csv` に最初の行を作る
4. `management/concurrency_control.yaml` を確認する
5. `state/project_state.yaml` を埋める
6. `roles/roles.yaml` と `policies/approvals.yaml` を調整する
7. 最初のticketを `tickets/` に作る
8. branch の置き方と lock の運用を決める
9. 進行に合わせて `ledger/` を更新する

## 最低限触る場所

- `documents/`
- `management/`
- `state/`
- `tickets/`
- `ledger/`
- `policies/`
- `roles/`

## ledger の中で重要なもの

- `progress.md`
- `progress_report.md`
- `lock_events.md`
- `decisions.md`
- `blockers.md`
- `handoffs.md`
- `communications.md`
- `document_register.md`
- `audit.md`
- `improvements.md`

## management の中で重要なもの

- `master_register.csv`
- `concurrency_control.yaml`

## worktree の考え方

- 並行作業の基本は `複数読取り + 単一書込み`
- worktree は必要なときだけ使う
- 実worktreeは repo の外へ置く
- 実パスは `management/master_register.csv` に残す
