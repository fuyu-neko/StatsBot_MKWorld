# StatsBot_MKWorld

[English](#english) | [日本語](#日本語)

---

## English

A Discord bot that provides player statistics and Mogi data for **Mario Kart World** and **Mario Kart 8 Deluxe** via the [MKCentral Lounge API](https://github.com/VikeMK/Lounge-API).

### Features

Players can be looked up by **lounge name**, **Discord ID**, **MKC ID**, or **Friend Code**.

**Public commands**

| Command | Description |
|---|---|
| `/mmr` | Display MMR for one or more players |
| `/averagemmr` | Show a player's average MMR |
| `/peakmmr` | Show a player's peak MMR |
| `/stats` | Show detailed statistics with an MMR history chart |
| `/lastmatch` | View a player's most recent match |
| `/table` | Look up a specific match by Table ID |
| `/fc` | Retrieve a player's Nintendo Switch Friend Code |
| `/namelog` | View a player's name change history |
| `/tiers` | Show performance broken down by tier |
| `/fs` | Show performance broken down by format |
| `/h2h` | Compare two players' shared matches (head-to-head) |
| `/partner` | Compare two players' shared matches as partners |
| `/scores` | Show a player's score breakdown |
| `/calc` | Calculate expected MMR changes for a specific match |
| `/predict` | Predict MMR changes for each finish position from a room post |
| `/streak` | Show a player's win/loss streaks |
| `/dd` | Show matches played and net MMR per day (last 14 days) |
| `/wd` | Show matches played and net MMR per week |
| `/md` | Show matches played and net MMR per month |
| `/first` | Show `/stats` for the first matches of a season |
| `/base` | Show players' base (placement) MMR |
| `/rank` | Show players' leaderboard rank |
| `/events` | Show how many events players have played |
| `/strikes` | Show a player's strikes of the last 30 days |
| `/leaderboard` | Show the top players |
| `/overallinfo` | Show how the players of a season are ranked |
| `/maketable` | Show a match as a table to submit again |
| `/lt` | Make an empty table to submit from a lineup |
| `/peak` | Same as `/peakmmr` |
| `/ts` | Same as `/tiers` |
| `/lm` | Same as `/lastmatch` |

**Channel settings** (changes require the Manage Channels permission)

| Command | Description |
|---|---|
| `/channel_game set` | Set the game that commands use in this channel |
| `/channel_game show` | Show the game that commands use in this channel |
| `/channel_game reset` | Remove the setting of this channel |

**Staff commands** (require the role configured by `Mods_Role_ID`)

| Command | Description |
|---|---|
| `/data` | Display raw player data |

See [docs/COMMANDS.md](./docs/COMMANDS.md) for full parameter details.

### Documentation

- **[docs/COMMANDS.md](./docs/COMMANDS.md)** — full command reference with all parameters

### Prerequisites

- Python 3.13 or later
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- A Discord Bot Token ([Discord Developer Portal](https://discord.com/developers/applications))

### Quick Start

```bash
# Clone the repository
git clone https://github.com/<your-username>/StatsBot_MKWorld.git
cd StatsBot_MKWorld

# Install dependencies
uv sync

# Create .env file
cp .env.example .env
# Edit .env and set your values (see below)

# Run the bot
uv run src/main.py
```

### Environment Variables

Create a `.env` file in the project root with the following:

```env
ENVIRONMENT=staging
DISCORD_BOT_TOKEN_STAGING=your_discord_bot_token_for_staging
DISCORD_BOT_TOKEN_PRODUCTION=your_discord_bot_token_for_production
CURRENT_SEASON_MKWORLD=4
CURRENT_SEASON_MK8DX=16
WEBSITE_URL=https://lounge.mkcentral.com
MKCentral_Site_URL=https://mkcentral.com
DEBUG_MODE=True
Mods_Role_ID=your_mod_role_id
```

| Variable | Description |
|---|---|
| `ENVIRONMENT` | Selects which token to use: `staging` or `production` |
| `DISCORD_BOT_TOKEN_STAGING` | Discord bot token used when `ENVIRONMENT=staging` |
| `DISCORD_BOT_TOKEN_PRODUCTION` | Discord bot token used when `ENVIRONMENT=production` |
| `CURRENT_SEASON_MKWORLD`, `CURRENT_SEASON_MK8DX` | Current season number of each lounge (optional; each release has a default) |
| `DATABASE_PATH` | Where the settings of the channels are stored (default: `data/settings.db`) |
| `WEBSITE_URL` | MKCentral Lounge API base URL |
| `MKCentral_Site_URL` | MKCentral website URL |
| `DEBUG_MODE` | Enable debug logging (`True`/`False`) |
| `Mods_Role_ID` | Discord role ID for staff permissions (separate multiple IDs with commas) |


### Docker

The image does not contain `.env`; it is passed in when the container starts. The settings of the channels are kept in `./data`, so keep that folder when you move or update the bot.

```bash
# Docker Compose (run again after editing .env or updating the code)
docker compose up -d --build

# Without Compose
docker build -t statsbot .
docker rm -f statsbot 2>/dev/null
docker run -d --name statsbot --restart unless-stopped \
  --mount type=bind,src="$PWD/.env",dst=/app/.env,readonly \
  -v "$PWD/data:/app/data" statsbot
```

Prefer the mount over `docker run --env-file`, which keeps the quotes around values and breaks the token.

### Development

```bash
# Run linter
uv run ruff check .
uv run ruff format --check .

# Run tests
uv run pytest

# Run pre-commit hooks
uv run pre-commit run --all-files
```

### Disclaimer

This is an unofficial tool. "Mario Kart" is a trademark of Nintendo. This project is **not affiliated with, endorsed by, or sponsored by Nintendo**. The bot relies on the public [MKCentral Lounge API](https://github.com/VikeMK/Lounge-API). Use this software at your own risk.

### License

This project is licensed under the [MIT License](LICENSE).

---

## 日本語

[MKCentral Lounge API](https://github.com/VikeMK/Lounge-API) を利用して、**マリオカートワールド** と **マリオカート8 デラックス** のプレイヤー統計情報や模擬データを提供する Discord Bot です。

### 機能

プレイヤーは **ラウンジ名**、**Discord ID**、**MKC ID**、**フレンドコード** で検索できます。

**一般コマンド**

| コマンド | 説明 |
|---|---|
| `/mmr` | 1 人または複数プレイヤーの MMR を表示 |
| `/averagemmr` | プレイヤーの平均 MMR を表示 |
| `/peakmmr` | プレイヤーの最高 MMR を表示 |
| `/stats` | MMR 推移グラフ付きの詳細な統計情報を表示 |
| `/lastmatch` | プレイヤーの直近の試合を表示 |
| `/table` | テーブル ID で特定の試合を検索 |
| `/fc` | プレイヤーの Nintendo Switch フレンドコードを取得 |
| `/namelog` | プレイヤーの名前変更履歴を表示 |
| `/tiers` | ティア別のパフォーマンスを表示 |
| `/fs` | フォーマット別のパフォーマンスを表示 |
| `/h2h` | 指定したプレイヤー間の戦績を表示 |
| `/partner` | 2 人のプレイヤーが同じチームで参加した試合の戦績を表示 |
| `/scores` | プレイヤーのスコア内訳を表示 |
| `/calc` | テーブル ID を指定して、予想される MMR 変動を計算 |
| `/predict` | 部屋の投稿文から、順位ごとの MMR 変動を予測 |
| `/streak` | プレイヤーの連勝・連敗を表示 |
| `/dd` | 直近 14 日間の日ごとの試合数と MMR 増減を表示 |
| `/wd` | 週ごとの試合数と MMR 増減を表示 |
| `/md` | 月ごとの試合数と MMR 増減を表示 |
| `/first` | シーズン最初の試合の `/stats` を表示 |
| `/base` | プレイヤーのベース MMR を表示 |
| `/rank` | プレイヤーの順位を表示 |
| `/events` | プレイヤーの参加試合数を表示 |
| `/strikes` | 直近 30 日間のストライクを表示 |
| `/leaderboard` | 上位プレイヤーを表示 |
| `/overallinfo` | シーズン全体のランク分布を表示 |
| `/maketable` | 試合を再提出用のテーブルとして表示 |
| `/lt` | メンバー表から空のテーブルを作成 |
| `/peak` | `/peakmmr` と同じ |
| `/ts` | `/tiers` と同じ |
| `/lm` | `/lastmatch` と同じ |

**チャンネルの設定**（変更には「チャンネルの管理」権限が必要）

| コマンド | 説明 |
|---|---|
| `/channel_game set` | このチャンネルでコマンドが使うゲームを設定 |
| `/channel_game show` | このチャンネルでコマンドが使うゲームを表示 |
| `/channel_game reset` | このチャンネルの設定を解除 |

**スタッフコマンド**（`Mods_Role_ID` で指定したロールが必要）

| コマンド | 説明 |
|---|---|
| `/data` | プレイヤーの生データを表示 |

各コマンドのパラメータ詳細は [docs/COMMANDS.md](./docs/COMMANDS.md) を参照してください。

### ドキュメント

- **[docs/COMMANDS.md](./docs/COMMANDS.md)** — 全コマンドのパラメータを含む詳細リファレンス

### 前提条件

- Python 3.13 以上
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Discord Bot トークン（[Discord Developer Portal](https://discord.com/developers/applications)）

### クイックスタート

```bash
# リポジトリをクローン
git clone https://github.com/<your-username>/StatsBot_MKWorld.git
cd StatsBot_MKWorld

# 依存パッケージをインストール
uv sync

# .env ファイルを作成
cp .env.example .env
# .env を編集して値を設定（下記参照）

# Bot を起動
uv run src/main.py
```

### 環境変数

プロジェクトルートに `.env` ファイルを作成し、以下の値を設定してください。

```env
ENVIRONMENT=staging
DISCORD_BOT_TOKEN_STAGING=your_discord_bot_token_for_staging
DISCORD_BOT_TOKEN_PRODUCTION=your_discord_bot_token_for_production
CURRENT_SEASON_MKWORLD=4
CURRENT_SEASON_MK8DX=16
WEBSITE_URL=https://lounge.mkcentral.com
MKCentral_Site_URL=https://mkcentral.com
DEBUG_MODE=True
Mods_Role_ID=your_mod_role_id
```

| 変数名 | 説明 |
|---|---|
| `ENVIRONMENT` | 使用するトークンを選択（`staging` または `production`） |
| `DISCORD_BOT_TOKEN_STAGING` | `ENVIRONMENT=staging` のときに使用される Discord Bot トークン |
| `DISCORD_BOT_TOKEN_PRODUCTION` | `ENVIRONMENT=production` のときに使用される Discord Bot トークン |
| `CURRENT_SEASON_MKWORLD`, `CURRENT_SEASON_MK8DX` | 各ラウンジの現在のシーズン番号（省略可。リリースごとに既定値あり） |
| `DATABASE_PATH` | チャンネルの設定の保存先（デフォルト: `data/settings.db`） |
| `WEBSITE_URL` | MKCentral Lounge API のベース URL |
| `MKCentral_Site_URL` | MKCentral ウェブサイトの URL |
| `DEBUG_MODE` | デバッグログの有効化（`True`/`False`） |
| `Mods_Role_ID` | スタッフ権限用の Discord ロール ID（複数ある場合はカンマ区切り） |


### Docker

イメージに `.env` は含まれず、コンテナの起動時に渡します。チャンネルの設定は `./data` に保存されるため、Bot の移動や更新の際もこのフォルダを残してください。

```bash
# Docker Compose を使う場合（.env の編集後やコードの更新後も同じコマンド）
docker compose up -d --build

# Compose を使わない場合
docker build -t statsbot .
docker rm -f statsbot 2>/dev/null
docker run -d --name statsbot --restart unless-stopped \
  --mount type=bind,src="$PWD/.env",dst=/app/.env,readonly \
  -v "$PWD/data:/app/data" statsbot
```

`docker run --env-file` は値を囲む引用符も残してしまい、トークンが正しく読めないため、上記のマウントを使ってください。

### 開発

```bash
# リンターの実行
uv run ruff check .
uv run ruff format --check .

# テストの実行
uv run pytest

# pre-commit フックの実行
uv run pre-commit run --all-files
```

### 免責事項

これは非公式のツールです。「マリオカート」は Nintendo の商標です。本プロジェクトは **Nintendo と提携しておらず、Nintendo から推奨・後援も受けていません**。本 Bot は公開されている [MKCentral Lounge API](https://github.com/VikeMK/Lounge-API) を利用しています。本ソフトウェアは自己責任でご利用ください。

### ライセンス

このプロジェクトは [MIT License](LICENSE) の下で公開されています。
