# Commands Reference

[English](#english) | [日本語](#日本語)

---

## English

All commands are Discord slash commands. Players can be looked up by **lounge name**, **Discord ID**, **MKC ID**, or **Friend Code**. When a name parameter is omitted, the caller's Discord ID is used.

The bot serves **MKWorld** and **MK8DX**. Commands use the `game_mode` you choose, or else the one set for the channel with [`/channel_game`](#channel_game-set), or else MKWorld 24p. MK8DX stats are available from **season 4** onwards.

### Public Commands

#### `/mmr`
Show Player MMR.

| Parameter | Required | Description |
|---|---|---|
| `names` | No | Comma-separated list of player names, Discord IDs, or MKC IDs |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |

#### `/stats`
Show detailed player statistics with an MMR history chart.

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Lounge name, Discord ID, or MKC ID |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |
| `last` | No | Only show stats for the last N matches (default: the whole season) |
| `style` | No | `Classic`, or `Card` to get a single image (default: `Classic`) |
| `tier` | No | Only matches of this tier |
| `format` | No | Only matches of this format, such as `2v2` |
| `partner` | No | Only matches with this player as a partner |

#### `/lastmatch`
Show a player's most recent verified match.

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Lounge name, Discord ID, or MKC ID |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the most recent match in any mode of the channel's game) |

#### `/table`
Show details for a specific match.

| Parameter | Required | Description |
|---|---|---|
| `table_id` | Yes | Table ID |

#### `/namelog`
View a player's name change history.

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Player name, Discord ID, or MKC ID |

#### `/fc`
Show a player's Nintendo Switch Friend Code.

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Player name, Discord ID, or MKC ID |

#### `/tiers`
Show a player's performance broken down by tier.

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Lounge name, Discord ID, or MKC ID |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |

#### `/fs`
Show a player's performance broken down by format (FFA, 2v2, 3v3, 4v4, 6v6, 8v8, 12v12).

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Lounge name, Discord ID, or MKC ID |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |

#### `/h2h`
Compare two players' shared matches (head-to-head).

| Parameter | Required | Description |
|---|---|---|
| `name1` | Yes | First player (lounge name, Discord ID, or MKC ID) |
| `name2` | No | Second player (defaults to you) |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |
| `style` | No | `Classic`, or `Card` to get a single image (default: `Classic`) |

#### `/partner`
Compare two players' shared matches as partners (matches where they were on the same team).

| Parameter | Required | Description |
|---|---|---|
| `name1` | Yes | First player (lounge name, Discord ID, or MKC ID) |
| `name2` | No | Second player (defaults to you) |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |

#### `/scores`
Show a player's score breakdown.

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Lounge name, Discord ID, or MKC ID |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |
| `tier` | No | Only matches of this tier |
| `last` | No | Limit to the last N matches (default: all) |
| `show_partner_scores` | No | Overlay partner scores on the plot (`Yes`/`No`, default: `No`) |
| `format` | No | Only matches of this format, such as `2v2` |
| `partner` | No | Only matches with this player as a partner |

#### `/calc`
Calculate expected MMR changes for a specific match.

| Parameter | Required | Description |
|---|---|---|
| `table_id` | Yes | Table ID for the match |

#### `/predict`
Predict the MMR change for each finish position from a room post. Rooms of 12 or 24 players are supported. The result is an estimate that assumes the other teams finish in seed order.

| Parameter | Required | Description |
|---|---|---|
| `text` | Yes | The room post, with entries like `1. name (5831 MMR)` or `1. a, b, c (5630 MMR)` |
| `seed` | No | Your seed (defaults to the team containing your lounge name) |

#### `/streak`
Show a player's win/loss streaks.

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Lounge name, Discord ID, or MKC ID |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |

#### `/dd`
Show events played and net MMR per day over the last 14 days.

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Lounge name, Discord ID, or MKC ID |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |
| `timezone` | No | Timezone abbreviation, e.g. `EST`, `JST` (default: `UTC`) |

#### `/wd`
Show events played and net MMR per week (Mon–Sun) for the season.

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Lounge name, Discord ID, or MKC ID |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |
| `timezone` | No | Timezone abbreviation, e.g. `EST`, `JST` (default: `UTC`) |

#### `/md`
Show events played and net MMR per month for the season.

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Lounge name, Discord ID, or MKC ID |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |
| `timezone` | No | Timezone abbreviation, e.g. `EST`, `JST` (default: `UTC`) |

#### `/averagemmr`
Show a player's average MMR.

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Lounge name, Discord ID, or MKC ID |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |

#### `/peakmmr`
Show a player's peak MMR.

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Lounge name, Discord ID, or MKC ID |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |

#### `/first`
Show the same as `/stats` for the first matches of a season.

| Parameter | Required | Description |
|---|---|---|
| `matches` | Yes | Number of matches |
| `name` | No | Lounge name, Discord ID, or MKC ID |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |
| `style` | No | `Classic`, or `Card` to get a single image (default: `Classic`) |
| `tier` | No | Only matches of this tier |
| `format` | No | Only matches of this format, such as `2v2` |
| `partner` | No | Only matches with this player as a partner |

#### `/base`
Show players' base MMR, which the placement gave, and its average.

| Parameter | Required | Description |
|---|---|---|
| `names` | No | Comma-separated list of player names, Discord IDs, or MKC IDs |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |

#### `/rank`
Show players' leaderboard rank.

| Parameter | Required | Description |
|---|---|---|
| `names` | No | Comma-separated list of player names, Discord IDs, or MKC IDs |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |

#### `/events`
Show how many events players have played.

| Parameter | Required | Description |
|---|---|---|
| `names` | No | Comma-separated list of player names, Discord IDs, or MKC IDs |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |

#### `/strikes`
Show a player's strikes of the last 30 days.

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Lounge name, Discord ID, or MKC ID |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |

#### `/leaderboard`
Show the top players, 10 per page.

| Parameter | Required | Description |
|---|---|---|
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |
| `page` | No | Page (default: 1) |

#### `/overallinfo`
Show the number of players, the average and median MMR and how many players each rank has.

| Parameter | Required | Description |
|---|---|---|
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |

#### `/maketable`
Show a match as a `!submit` text, to edit and submit it again.

| Parameter | Required | Description |
|---|---|---|
| `table_id` | Yes | Table ID |

#### `/lt`
Make a `!submit` text without scores from a lineup. The **Make table** entry in the Apps menu of a message does the same for that message.

| Parameter | Required | Description |
|---|---|---|
| `lineup` | Yes | A `!scoreboard` command, a room post or names separated by commas |

#### `/peak`
Same as `/peakmmr`.

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Lounge name, Discord ID, or MKC ID |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |

#### `/ts`
Same as `/tiers`.

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Lounge name, Discord ID, or MKC ID |
| `season` | No | Season number (default: current season) |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the setting of the channel) |

#### `/lm`
Same as `/lastmatch`.

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Lounge name, Discord ID, or MKC ID |
| `game_mode` | No | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` (default: the most recent match in any mode of the channel's game) |

### Channel Settings

These commands only work in servers. Threads follow their parent channel unless they have their own setting.

#### `/channel_game set`
Set the game that commands use in this channel. Requires the **Manage Channels** permission.

| Parameter | Required | Description |
|---|---|---|
| `game_mode` | Yes | `MKWorld 24p`, `MKWorld 12p` or `MK8DX` |

#### `/channel_game show`
Show the game that commands use in this channel.

#### `/channel_game reset`
Remove the setting of this channel. Requires the **Manage Channels** permission.

### Staff Commands

These commands require the role specified by `Mods_Role_ID` in `.env`.

#### `/data`
Display raw player data (MKC ID, Discord ID, country code, hidden flag).

| Parameter | Required | Description |
|---|---|---|
| `name` | No | Player name, Discord ID, or MKC ID |

---

## 日本語

すべて Discord スラッシュコマンドです。プレイヤーは **ラウンジ名**、**Discord ID**、**MKC ID**、**フレンドコード** で検索できます。`name` 系パラメータを省略した場合、コマンド実行者の Discord ID が使用されます。

この Bot は **MKWorld** と **MK8DX** の両方に対応します。コマンドは、指定した `game_mode`、[`/channel_game`](#channel_game-set-1) で設定したチャンネルの既定、MKWorld 24p の順に使います。MK8DX の対応シーズンは **シーズン 4 以降** です。

### 一般コマンド

#### `/mmr`
プレイヤーの MMR を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `names` | No | プレイヤー名・Discord ID・MKC ID のカンマ区切りリスト |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |

#### `/stats`
MMR 推移グラフ付きの詳細なプレイヤー統計情報を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | ラウンジ名・Discord ID・MKC ID |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |
| `last` | No | 直近 N 試合のみで統計を集計（デフォルト: シーズン全体） |
| `style` | No | `Classic`、または1枚の画像にまとめる `Card`（デフォルト: `Classic`） |
| `tier` | No | この tier の試合のみ |
| `format` | No | `2v2` など、この形式の試合のみ |
| `partner` | No | このプレイヤーと組んだ試合のみ |

#### `/lastmatch`
プレイヤーの直近のアップデート済み試合を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | ラウンジ名・Discord ID・MKC ID |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルのゲームの全モードのうち最も新しい試合） |

#### `/table`
特定の試合の詳細を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `table_id` | Yes | テーブル ID |

#### `/namelog`
プレイヤーの名前変更履歴を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | プレイヤー名・Discord ID・MKC ID |

#### `/fc`
プレイヤーの Nintendo Switch フレンドコードを表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | プレイヤー名・Discord ID・MKC ID |

#### `/tiers`
プレイヤーのティア別パフォーマンスを表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | ラウンジ名・Discord ID・MKC ID |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |

#### `/fs`
プレイヤーのフォーマット別（FFA・2v2・3v3・4v4・6v6・8v8・12v12）パフォーマンスを表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | ラウンジ名・Discord ID・MKC ID |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |

#### `/h2h`
2 人のプレイヤーが同席した試合を比較。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name1` | Yes | 1 人目のプレイヤー（ラウンジ名・Discord ID・MKC ID） |
| `name2` | No | 2 人目のプレイヤー（省略時は実行者） |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |
| `style` | No | `Classic`、または1枚の画像にまとめる `Card`（デフォルト: `Classic`） |

#### `/partner`
2 人のプレイヤーが同じチームで参加した試合の戦績を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name1` | Yes | 1 人目のプレイヤー（ラウンジ名・Discord ID・MKC ID） |
| `name2` | No | 2 人目のプレイヤー（省略時は実行者） |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |

#### `/scores`
プレイヤーのスコア内訳を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | ラウンジ名・Discord ID・MKC ID |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |
| `tier` | No | この tier の試合のみ |
| `last` | No | 直近 N 試合に限定（デフォルト: 全試合） |
| `show_partner_scores` | No | パートナーのスコアをグラフに重ねて表示（`Yes`/`No`、デフォルト: `No`） |
| `format` | No | `2v2` など、この形式の試合のみ |
| `partner` | No | このプレイヤーと組んだ試合のみ |

#### `/calc`
特定の試合における予想 MMR 変動を計算。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `table_id` | Yes | 試合のテーブル ID |

#### `/predict`
部屋の投稿文から、順位ごとの MMR 変動を予測。12 人または 24 人の部屋に対応。ほかのチームがシード順に並ぶと仮定した目安です。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `text` | Yes | 部屋の投稿文（`1. name (5831 MMR)` や `1. a, b, c (5630 MMR)` の形式） |
| `seed` | No | 自分のシード番号（デフォルト: 自分のラウンジ名を含むチーム） |

#### `/streak`
プレイヤーの連勝・連敗を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | ラウンジ名・Discord ID・MKC ID |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |

#### `/dd`
直近 14 日間の日ごとの試合数と MMR 増減を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | ラウンジ名・Discord ID・MKC ID |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |
| `timezone` | No | タイムゾーン略称（例: `EST`, `JST`、デフォルト: `UTC`） |

#### `/wd`
シーズン中の週（月〜日）ごとの試合数と MMR 増減を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | ラウンジ名・Discord ID・MKC ID |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |
| `timezone` | No | タイムゾーン略称（例: `EST`, `JST`、デフォルト: `UTC`） |

#### `/md`
シーズン中の月ごとの試合数と MMR 増減を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | ラウンジ名・Discord ID・MKC ID |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |
| `timezone` | No | タイムゾーン略称（例: `EST`, `JST`、デフォルト: `UTC`） |

#### `/averagemmr`
プレイヤーの 平均MMR を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | ラウンジ名・Discord ID・MKC ID |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |

#### `/peakmmr`
プレイヤーの 最高MMR を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | ラウンジ名・Discord ID・MKC ID |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |

#### `/first`
シーズン最初の試合について `/stats` と同じ内容を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `matches` | Yes | 試合数 |
| `name` | No | ラウンジ名、Discord ID、または MKC ID |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |
| `style` | No | `Classic`、または 1 枚の画像で表示する `Card`（デフォルト: `Classic`） |
| `tier` | No | この tier の試合のみ |
| `format` | No | `2v2` など、この形式の試合のみ |
| `partner` | No | このプレイヤーと組んだ試合のみ |

#### `/base`
プレイヤーのベース MMR（プレイスメントで決まった MMR）と、その平均を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `names` | No | プレイヤー名、Discord ID、または MKC ID のカンマ区切りリスト |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |

#### `/rank`
プレイヤーのリーダーボード順位を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `names` | No | プレイヤー名、Discord ID、または MKC ID のカンマ区切りリスト |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |

#### `/events`
プレイヤーの参加試合数を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `names` | No | プレイヤー名、Discord ID、または MKC ID のカンマ区切りリスト |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |

#### `/strikes`
直近 30 日間のストライクを表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | ラウンジ名、Discord ID、または MKC ID |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |

#### `/leaderboard`
上位プレイヤーを 1 ページ 10 人ずつ表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |
| `page` | No | ページ（デフォルト: 1） |

#### `/overallinfo`
プレイヤー数、MMR の平均と中央値、ランクごとの人数を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |

#### `/maketable`
試合を `!submit` の形式で表示。修正して再提出するときに使います。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `table_id` | Yes | Table ID |

#### `/lt`
メンバー表から、スコアが空の `!submit` テキストを作成。メッセージを右クリックして「アプリ」→ **Make table** を選んでも同じことができます。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `lineup` | Yes | `!scoreboard` コマンド、部屋の投稿、またはカンマ区切りの名前 |

#### `/peak`
`/peakmmr` と同じ。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | ラウンジ名・Discord ID・MKC ID |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |

#### `/ts`
`/tiers` と同じ。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | ラウンジ名・Discord ID・MKC ID |
| `season` | No | シーズン番号（デフォルト: 現在のシーズン） |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルの設定） |

#### `/lm`
`/lastmatch` と同じ。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | ラウンジ名・Discord ID・MKC ID |
| `game_mode` | No | `MKWorld 24p`、`MKWorld 12p`、`MK8DX`（デフォルト: チャンネルのゲームの全モードのうち最も新しい試合） |

### チャンネルの設定

サーバー内でのみ使えます。スレッドは、個別に設定しない限り親チャンネルの設定に従います。

#### `/channel_game set`
このチャンネルでコマンドが使うゲームを設定。**チャンネルの管理**権限が必要です。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `game_mode` | Yes | `MKWorld 24p`、`MKWorld 12p`、`MK8DX` |

#### `/channel_game show`
このチャンネルでコマンドが使うゲームを表示。

#### `/channel_game reset`
このチャンネルの設定を解除。**チャンネルの管理**権限が必要です。

### スタッフコマンド

`.env` の `Mods_Role_ID` で指定したロールが必要です。

#### `/data`
プレイヤーの生データ（MKC ID、Discord ID、国コード、Hidden フラグなど）を表示。

| パラメータ | 必須 | 説明 |
|---|---|---|
| `name` | No | プレイヤー名・Discord ID・MKC ID |
