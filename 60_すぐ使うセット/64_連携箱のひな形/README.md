# 軽量連携ツール スターターキット

## 1. これは何か

これは、
`本部 ↔ 事業 ↔ 担当`
のやり取りを、
軽く回すための雛形です。

## 2. 何が入っているか

- mailbox
- tracking
- examples

`examples` には、
本部報告と handoff の見本が入っています。

## 3. 最初の使い方

1. `mailbox` を使う組織のルートへ置く
2. packet を `outbox` か `handoff` に置く
3. tracking を更新する
4. ポータルで流れを見る

## 4. 守ること

- packet_id を振る
- thread_id を振る
- created_at と updated_at を入れる
- 返答先を書く
- status を更新する

## 5. 一文でまとめる

`やり取りは、軽い連携箱で始めて、tracking で追う。`
