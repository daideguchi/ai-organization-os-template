# AI組織 最小DB設計標準

作成日: 2026-03-10  
目的: AI組織で、何をDBで持ち、何をファイルで持つかを最小限で固定する

## 1. 先に結論

はい。

`最小DB設計がまだ無い`
のは、
かなり大きい論点です。

理由は単純です。

- 誰が何をしているかが散る
- やり取りの追跡が弱くなる
- 今の正解が何かを1か所で持てない
- ポータルの表示元がばらける

なので、
`全部をいきなりDB化`
ではなく、
`最低限だけDBで持つ`
のがよいです。

## 2. 基本方針

この標準では、次の3層で考える。

1. `事実は DB`
2. `人間向け要約は contract`
3. `説明や長文は file`

つまり、

- 生の事実
- 状態
- やり取り
- 数字

は DB に入れる。

一方で、

- README
- AGENTS.md
- 議論メモ
- 長い説明
- 提案書

は file のままでよい。

## 3. 最低限必要な12表

最小構成は、次の12表とする。

1. `org_units`
2. `products`
3. `actors`
4. `role_assignments`
5. `work_items`
6. `packets`
7. `artifacts`
8. `fact_snapshots`
9. `decisions`
10. `metric_snapshots`
11. `current_truth_contracts`
12. `current_truth_snapshots`

## 4. 12表をやさしく言うと

### 4-1. 組織まわり

- `org_units`: 本部、事業、担当
- `products`: 事業、案件、プロダクト
- `actors`: 人間、AI、terminal
- `role_assignments`: 誰が何の役か

### 4-2. 仕事まわり

- `work_items`: 今やっている仕事
- `packets`: 報告、依頼、handoff
- `artifacts`: 正本ファイルの所在

### 4-3. 事実と判断

- `fact_snapshots`: 観測した事実
- `decisions`: 決まったこと
- `metric_snapshots`: 進捗や数字

### 4-4. current truth

- `current_truth_contracts`: 要約の型
- `current_truth_snapshots`: 今の公式な見方

## 5. 何をDBに入れないか

次は、最初から無理にDBへ入れない。

- 長い会話の全文
- README の本文
- AGENTS.md の本文
- スライドや提案書の中身
- 細かい考察メモ

これらは file のままでよい。

DB には、
`何があるか`
`どこにあるか`
`今どういう状態か`
だけを持てば十分です。

## 6. 最初のおすすめ

ローカルでは、
まず `SQLite` でよいです。

理由:

- 1ファイルで持てる
- Mac で軽い
- バックアップしやすい
- 後から Postgres に寄せやすい

最初の置き場所は、たとえばこれでよい。

`ops/ai_org.sqlite3`

## 7. ポータルとどうつなぐか

ポータルは、最初から DB を直接全部読む必要はない。

最初は、

- `current_truth_snapshots`
- `metric_snapshots`
- `packets`

この3つを材料にすれば十分です。

これで次が出せる。

- 全体 meter
- 人間判断待ち
- やり取りタイムライン
- いまの公式な見方

## 8. 最初の導入手順

1. 12表の空箱を作る
2. `actors` と `role_assignments` を入れる
3. `work_items` と `packets` を入れる
4. `current_truth_contracts` を決める
5. `current_truth_snapshots` を1行ずつ出す
6. ポータルへつなぐ

## 8-1. 初回ヒアリングの直後に入れるもの

このパッケージの理想の使い方は、
`導入したいディレクトリに入れて、最初の文章をAIへ渡す`
ことです。

そのあとAIは、

1. ヒアリングする
2. ゴールを整理する
3. マイルストーンを決める
4. 最初の役割配置を返す

という順で動きます。

その直後に、最低でも次をDBへ入れる。

- `products`: 何の事業や案件か
- `actors`: 誰が動くか
- `role_assignments`: どの役を持つか
- `work_items`: ゴール / マイルストーン / 最初の仕事
- `current_truth_snapshots`: いま公式に採用した見方

## 8-2. ゴールとマイルストーンはどこへ入れるか

おすすめは次です。

- 最終ゴール: `work_items` の `work_type=goal`
- 中間目標: `work_items` の `work_type=milestone`
- 今日やること: `work_items` の `work_type=task`

これで、
`長い説明はファイル`
のまま残しつつ、
`進行管理はDB`
で持てる。

## 8-3. 最初のseedの順番

最初のseedは、次の順でよい。

1. `org_units`
2. `products`
3. `actors`
4. `role_assignments`
5. `work_items`
6. `current_truth_contracts`
7. `current_truth_snapshots`
8. `packets`

つまり、
最初から全部を埋めようとしなくてよい。

まずは、
`誰が`
`何を目指して`
`どこまで進めるか`
が見えれば十分である。

## 8-4. どの表を誰が更新するか

- `actors / role_assignments`: Boss か調整役
- `work_items`: Boss / 企画 / 調整役
- `packets`: 各担当
- `decisions`: 人間判断後に記録係
- `metric_snapshots`: 記録係か集計係
- `current_truth_snapshots`: 調整役か記録整理

## 9. DDFX案の取り込み方

DDFX から来た案は、かなりよいです。

特に次の考え方は、そのまま採用してよいです。

- `facts は DB first`
- `current truth は contract first`
- `master_register は current_truth_snapshots の人間向け出力`

つまり、
`DBの生テーブル名を人間に見せる`
のではなく、
`人間には要約された公式見解を見せる`
のがよいです。

## 10. 一文でまとめる

`AI組織では、事実と状態は最小DBで持ち、人間には contract を通したやさしい要約を返す。`
