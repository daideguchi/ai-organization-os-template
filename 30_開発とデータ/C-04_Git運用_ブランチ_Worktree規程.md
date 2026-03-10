# Git運用 ブランチ / Worktree 規程

作成日: 2026-03-09  
目的: 人間でもAIでも、同じやり方で安全に並行開発できるようにする

## 1. 先に結論

Gitで開発するなら、次を共通ルールにする。

1. `main` は public に出してよいテンプレートだけを持つ
2. この repo では、普段のテンプレート整備は `main` で進めてよい
3. 大きい実験や切り戻しが必要なときだけ branch を切る
4. 基本は `複数読取り + 単一書込み`
5. worktree は `必要なときだけ使う`
6. branch と lock の対応を台帳へ残す

これで、誰が開発AIを回しても同じ筋で動ける。

## 2. branch と worktree の違い

| 項目 | 役割 |
|---|---|
| branch | 変更の筋を分ける |
| worktree | 作業場所を分ける |

branch は「どの変更の話か」を分ける。  
worktree は「どこでその変更を作業しているか」を分ける。

## 3. なぜ必要か

AI組織では、同時に複数の作業が走る。

そのとき、1つの作業場所で全部やると、次が起きやすい。

- 別ticketの変更が混ざる
- stash に頼り始める
- checkout の切り替えで事故が起きる
- 何の作業中か分からなくなる

だから、変更の筋は branch で分ける。  
ただし、作業場所まで毎回分ける必要はない。

基本は、

- 読む作業は並行でよい
- 書く作業は1つずつに絞る

で回す。

## 3-1. `main` と作業 branch の分け方

この repo では、次で分ける。

### この repo の基本方針

この repo は、
`public に出してよいテンプレートを育てる場所`
として使う。

そのため、
普段の文書整備やテンプレート更新は、
`main` で進めてよい。

ただし、次のようなときだけ branch を切る。

- 失敗したら戻しやすくしたい大きな変更
- 複数人で同時に別の案を試すとき
- 公開前にまとめて確認したいとき
- 実案件用の一時的な試作を分けたいとき

### `main` に置くもの

- 規程
- テンプレート
- スターターキット
- 共通で使うポータル
- 汎用サンプル

### `main` に置かないもの

- 細かい作業記録
- その場のやり取りログ
- 今この瞬間の役割配置
- 個別案件だけの生データ

つまり、
`main = 配るための型`
と考える。

### 作業 branch に置くもの

- 途中の整理
- 試作
- 一時的な実験
- 案件ごとの細かいメモ

### ローカルだけで持つもの

- `Z-98_作業記録.md`
- `Z-21_現在の役割配置と組織図.md`
- `Z-20_AI稼働ログ`

これらは、
Git の main へは上げない。

## 3-2. remote は2つ以上つなげられる

はい。

Git の remote は、
`origin` だけでなく
`private`
などを追加して、
2本以上つなげられる。

たとえば、

- `origin`: public のテンプレート置き場
- `private`: 非公開の保管庫

という分け方ができる。

コマンドの形は、たとえば次の通り。

`git remote add private <URL>`

ただし、この repo の今の標準は、
まず
`origin の main にテンプレートだけを置く`
で十分である。

非公開の保管庫が本当に必要になったときだけ、
2本目の remote を足す。

## 4. branch の共通ルール

### 4-1. 基本

- `main` は保護する
- 普段のテンプレート更新は `main` へ進めてよい
- 大きい実験だけ branch を切る
- branch 名には `ticket_id` を必ず入れる
- merge 後は不要 branch を消す

### 4-2. branch 名

形式:

`{type}/{project_id}-{ticket_id}-{short-slug}`

例:

- `feat/PROJ-ELETAS-001-T-023-user-search`
- `fix/PROJ-ELETAS-001-T-024-login-error`
- `docs/PROJ-ELETAS-001-T-025-ui-note`

### 4-3. type の使い分け

- `feat`: 新機能
- `fix`: 不具合修正
- `refactor`: 振る舞いを変えない整理
- `docs`: 文書更新
- `test`: テスト追加、修正
- `chore`: 雑務、設定変更

### 4-4. 例外

緊急修正は `hotfix` を使ってよい。

例:

`hotfix/PROJ-ELETAS-001-T-099-prod-login`

ただし、緊急対応でも台帳更新は省略しない。

## 5. worktree の共通ルール

### 5-1. worktree を使う場面

worktree は必須ではない。  
次のどれかに当てはまるときだけ使う。

- 同じrepoで複数ticketを並行で進める
- AIと人間が同時に別作業をする
- review待ちの作業を残したまま、別ticketへ進みたい
- release対応と新機能開発を分けたい

### 5-2. 基本

- 重い並行作業だけ `1 ticket 1 worktree`
- 1つの worktree では原則 1 ticket だけ扱う
- 別ticketに触るときは、別 branch / 別 worktree を作る
- worktree の実パスは統合管理台帳へ残す
- merge 完了後は worktree を片付ける

### 5-3. 置き場所

実際の worktree は、repo の外に置く。

例:

- `/path/to/worktrees/PROJ-ELETAS-001-T-023`
- `/path/to/worktrees/PROJ-ELETAS-001-T-024`

repo の中に実worktreeを作ると、管理が分かりにくくなりやすい。  
だから、原則として sibling か専用ディレクトリへ置く。

### 5-4. path の考え方

形式:

`/ABS/PATH/TO/worktrees/{project_id}-{ticket_id}`

例:

`/Users/dd/worktrees/PROJ-ELETAS-001-T-023`

## 6. 台帳に必ず残すこと

統合管理台帳に、少なくとも次を残す。

- `ticket_id`
- `branch_name`
- `worktree_path` （使うときだけ）
- `schedule_status`
- `current_owner`
- `state`
- `last_update_at`

これを残しておくと、

- 今どのbranchで作業しているか分かる
- どの作業場所が生きているか分かる
- AI交代時の引き継ぎがしやすい

## 7. AIの標準フロー

AIは次の順で動く。

1. `AGENTS.md` を読む
2. 統合管理台帳を見る
3. 自分の `ticket_id` を確認する
4. `management/concurrency_control.yaml` を読む
5. branch がなければ作る
6. 書込み前に lock を取る
7. 必要なときだけ worktree を使う
8. 実装する
9. テストする
10. PR を作る
11. merge 後に lock を外す
12. worktree を使った場合だけ片付ける
13. 台帳を最終更新する

## 8. 簡単な図

```text
ticket を受ける
   ↓
branch を作る
   ↓
書込み lock を取る
   ↓
必要なら worktree を作る
   ↓
台帳へ branch / lock / 必要なら worktree を記録
   ↓
実装とテスト
   ↓
PR と review
   ↓
merge
   ↓
lock を外す
   ↓
使ったときだけ worktree を片付ける
   ↓
台帳を更新して完了
```

## 9. 人間向けの注意

- stash 前提の運用にしない
- 1つの作業場所で何でもやらない
- 「いま何の作業中か分かる」状態を保つ
- branch と lock の対応を台帳で見える化する
- worktree は便利だが、デフォルト運用にしなくてよい

## 10. 一文でまとめる

`branch は変更の筋であり、基本は単一書込みで守る。worktree は必要なときだけ使う。`
