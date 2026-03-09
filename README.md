# Marriage

## 複数エージェント討論アプリ（婚活観のズレ可視化）

このリポジトリは、**「婚活の正解判定」ではなく、価値観の前提差を可視化する**ための
マルチエージェント討論アプリの最小プロトタイプ設計をまとめたものです。

---

## 1. 目的

このアプリの目的は以下です。

- 男性側が「不公平」と感じるポイントを構造化する
- 女性側が「リスク」と感じるポイントを構造化する
- 同じプロフィールでも評価が割れる理由（前提の違い）を示す

> 誰が正しいかを決めるのではなく、**なぜ評価が割れたか**を説明するのがゴール。

---

## 2. 最小構成（MVP）

### 画面

1. **条件入力画面**
   - 年齢 / 年収 / 学歴 / 職種 / 居住地
   - 見た目自己評価 / 結婚希望時期 / 子ども希望
   - 家事分担意識 / 趣味 / 相手に求める条件
2. **討論画面**
   - 6エージェントがラウンド制で発言
   - 論点タグ（年収・年齢・共感性など）を自動付与
3. **分析サマリー画面**
   - 評価差の大きい論点トップ3
   - 男女群の共通認識
   - 男女でズレた前提

### エージェント

- 男性AI 3人（例）
  - 市場価値重視
  - 性格重視
  - 高望み批判傾向
- 女性AI 3人（例）
  - 条件重視
  - 安心感重視
  - 「いい人不足」認識傾向

### ラウンド設計

- **Round 1: 個別評価**（点数 + 理由）
- **Round 2: 反論**（他者意見への異議）
- **Round 3: 再評価**（点数修正）
- **Round 4: 総括**（評価差を生んだ前提の整理）

---

## 3. 技術スタック（シンプル版）

- Frontend: **Next.js**
- Backend: **FastAPI**
- LLM: **OpenAI API**（将来的に Bedrock 切替可能）
- DB: **SQLite**（ローカル）/ **PostgreSQL**（本番）

### 役割分担

#### FastAPI

- ペルソナ読み込み
- 討論進行（ラウンド制御）
- 発言ログ保存
- 最終サマリー生成

#### Next.js

- 入力フォーム
- 討論ログの時系列表示（チャットUI）
- 可視化（レーダー・ヒートマップ・論点一覧）

---

## 4. データ設計（最小）

### `profiles`

対象プロフィール（入力された男女1組）

- `id`
- `male_profile_json`
- `female_profile_json`
- `created_at`

### `agent_personas`

各AIの固定ペルソナ

- `id`
- `name`
- `side` (`male` / `female`)
- `stance`（例: 条件重視, 自責型）
- `bias_json`（何に敏感か）
- `tone`（断定, 穏やか, ロジカル等）

### `debate_sessions`

討論単位

- `id`
- `profile_id`
- `status`
- `started_at`
- `finished_at`

### `debate_messages`

発言ログ

- `id`
- `session_id`
- `round_no`
- `agent_id`
- `message`
- `scores_json`（見た目/安定性/将来性/...）
- `topics_json`（年収, 年齢, 共感性, etc.）
- `created_at`

### `session_summaries`

最終分析

- `id`
- `session_id`
- `consensus_male_json`
- `consensus_female_json`
- `gap_points_json`
- `major_misunderstandings_json`

---

## 5. API設計（草案）

### `POST /sessions`

討論セッション開始

- 入力: 男女プロフィール
- 出力: `session_id`

### `POST /sessions/{id}/run`

ラウンド1〜4を実行

- 入力: オプション（max_turns 等）
- 出力: 実行結果ステータス

### `GET /sessions/{id}/messages`

討論ログ取得（時系列）

### `GET /sessions/{id}/summary`

分析サマリー取得

---

## 6. エージェント設定の基本テンプレート

各エージェントには以下を固定で持たせる。

- 基本属性（年齢感、恋愛観、結婚観）
- バイアス（条件敏感、感情敏感、自己責任/構造問題寄り）
- 発言スタイル（断定、共感、皮肉、データ重視）
- 評価軸の重み（見た目、安定性、将来性、会話力、家庭適性、誠実さ）

これにより、同一入力でもエージェント間で評価差が発生し、
「議論による変化（再評価）」まで観測できる。

---

## 7. 可視化

- **レーダーチャート**: 各エージェントの評価軸スコア
- **男女差ヒートマップ**: 男性AI高評価 / 女性AI低評価の論点を色分け
- **論点ランキング**: 発言頻度 × 感情強度 × 評価差で重要度付け

---

## 8. 実装ロードマップ

### Phase 1（1〜2日）

- FastAPIで固定ペルソナ6人をロード
- 1セッションのラウンド実行
- SQLiteに発言ログ保存

### Phase 2（2〜4日）

- Next.jsで3画面実装
- 討論ログ表示
- サマリー表示

### Phase 3（追加）

- 可視化強化（レーダー/ヒートマップ）
- 地域/年代ペルソナ差し替え
- 再婚・子あり等シナリオ別比較

---

## 9. まず作るべき最小プロトタイプ

以下だけ実装すれば、価値検証が可能。

- エージェント6人
- 入力プロフィール1組
- 討論3〜4ラウンド
- 最終的なズレ要点3つ
- 発言ログの時系列表示

この段階で、単なるマッチ判定では得られない
**「前提のズレの構造」** をユーザーに示せる。

---

## 10. 巨大SQLの依存関係可視化スクリプト

`CREATE TEMP TABLE ... AS SELECT ...` を連鎖するSQLを、
テーブル依存グラフ（DAG）として可視化するためのスクリプトを追加しています。

- スクリプト: `scripts/sql_lineage_visualizer.py`
- 対応フォーマット: `mermaid` / `dot`

### 使い方

```bash
python3 scripts/sql_lineage_visualizer.py path/to/query.sql --format mermaid --output lineage.mmd
python3 scripts/sql_lineage_visualizer.py path/to/query.sql --format dot --output lineage.dot
```

### 想定入力（例）

- `CREATE TEMP TABLE tmp_a AS SELECT ... FROM raw_x;`
- `CREATE TEMP TABLE tmp_b AS SELECT ... FROM tmp_a JOIN raw_y ...;`
- `CREATE TABLE final_table AS SELECT ... FROM tmp_b;`
- `INSERT INTO final_table SELECT ... FROM tmp_c;`

### 補足

- `FROM` / `JOIN` から参照元テーブルを抽出し、`参照元 -> 作成先` のエッジを作成します。
- `WITH` 句のCTE名は内部名として扱い、外部テーブル依存には含めません。
- SQLが非常に特殊な方言の場合は、正規表現の調整が必要になることがあります。
