# worktree 運用メモ

このフォルダは、実際の worktree を置く場所ではない。

ここは、worktree の考え方を確認するためのメモ置き場である。

## ルール

- 実worktreeは repo の外へ置く
- worktree は必須ではない
- 並行作業の基本は `複数読取り + 単一書込み`
- 重い並行作業だけ `1 ticket 1 worktree` を使う
- worktree の実パスは `management/master_register.csv` に残す
- merge 後は worktree を片付ける

## 例

- `/Users/dd/worktrees/PROJ-SAMPLE-001-T-023`
- `/Users/dd/worktrees/PROJ-SAMPLE-001-T-024`
