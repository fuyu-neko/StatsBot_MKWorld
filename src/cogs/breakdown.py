import datetime as dt
import os
import statistics

import discord
from discord import app_commands
from discord.ext import commands

import common.constants as constants
import common.data_handler as data_handler
from common import game_config as cfg
from common.command_options import game_mode_option, reject_unsupported_season
from common.plotting import create_formats_plot, create_scores_plot, create_tiers_plot

TIER_ORDER = [
    "SQ",
    "X",
    "S",
    "AB",
    "A",
    "B",
    "BC",
    "C",
    "CD",
    "D",
    "DE",
    "E",
    "EF",
    "F",
]

_FORMAT_TO_TEAM_SIZE = {
    "FFA": 1,
    "2v2": 2,
    "3v3": 3,
    "4v4": 4,
    "6v6": 6,
    "8v8": 8,
    "12v12": 12,
}

_TEAM_SIZE_TO_FORMAT = {size: name for name, size in _FORMAT_TO_TEAM_SIZE.items()}

# 8v8 and 12v12 need 24 players, so they never occur in a 12p-only lounge.
FORMAT_ORDER = [
    name
    for name, size in _FORMAT_TO_TEAM_SIZE.items()
    if cfg.MAX_PLAYERS % size == 0 and cfg.MAX_PLAYERS // size >= 2
]


def _derive_format(num_teams: int, game_mode: str) -> str:
    total = 24 if game_mode == "24p" else 12
    if not num_teams or total % num_teams != 0:
        return "?"
    return _TEAM_SIZE_TO_FORMAT.get(total // num_teams, "?")


class Breakdown(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="tiers", description=f"Show {cfg.DISPLAY_NAME} Player Performance by Tier"
    )
    @app_commands.describe(
        name="Lounge name, discord id, mkc id (optional)",
        season="Season number (default: current season)",
    )
    @game_mode_option
    async def tiers(
        self,
        interaction: discord.Interaction,
        name: str | None = None,
        season: int | None = int(os.getenv("CURRENT_SEASON")),
        game_mode: str | None = cfg.DEFAULT_GAME_MODE,
    ):
        if await reject_unsupported_season(interaction, season):
            return
        await interaction.response.defer()

        if name is None:
            name = str(interaction.user.id)
        player = await data_handler.fetch_player_info(name, season, game_mode)

        if player is None:
            await interaction.followup.send(
                f"Player '{name}' not found.", ephemeral=True
            )
            return

        table_events = [
            e for e in player.get("mmrChanges", []) if e.get("reason") == "Table"
        ]
        if not table_events:
            await interaction.followup.send(
                "You have to play at least 1 match to check your tier stats.",
                ephemeral=True,
            )
            return

        tier_order = TIER_ORDER

        buckets = {}
        for e in table_events:
            t = e.get("tier", "?")
            b = buckets.setdefault(
                t,
                {
                    "events": 0,
                    "delta_sum": 0,
                    "rank_sum": 0,
                    "score_sum": 0,
                    "wins": 0,
                    "win_delta_sum": 0,
                    "loss_delta_sum": 0,
                    "losses": 0,
                    "firsts": 0,
                    "tops": 0,
                    "bottoms": 0,
                },
            )
            b["events"] += 1
            delta = e.get("mmrDelta", 0)
            rank = e.get("rank", 0)
            num_teams = e.get("numTeams", 1) or 1
            b["delta_sum"] += delta
            b["rank_sum"] += rank
            b["score_sum"] += e.get("score", 0)
            if delta > 0:
                b["wins"] += 1
                b["win_delta_sum"] += delta
            elif delta < 0:
                b["losses"] += 1
                b["loss_delta_sum"] += delta
            if rank == 1:
                b["firsts"] += 1
            if rank <= num_teams * 0.25:
                b["tops"] += 1
            if rank > num_teams * 0.75:
                b["bottoms"] += 1

        sorted_tiers = sorted(
            buckets.items(),
            key=lambda kv: (
                tier_order.index(kv[0]) if kv[0] in tier_order else len(tier_order)
            ),
        )

        tier_rows = []
        for tier_name, b in sorted_tiers:
            n = b["events"]
            tier_rows.append(
                {
                    "tier": tier_name,
                    "n": n,
                    "win_rate": b["wins"] / n * 100,
                    "avg_delta": b["delta_sum"] / n,
                    "total": b["delta_sum"],
                    "avg_rank": b["rank_sum"] / n,
                    "avg_score": b["score_sum"] / n,
                    "firsts": b["firsts"],
                    "tops": b["tops"],
                    "bottoms": b["bottoms"],
                }
            )

        plot_image = create_tiers_plot(
            tier_rows=tier_rows,
            season=season,
            player_name=player["name"],
            country_code=player.get("countryCode", ""),
            game_mode=game_mode,
        )
        file = discord.File(plot_image, filename="tiers.png")

        rank_data = constants.get_rank_info(player["rank"])
        embed = discord.Embed(
            title=f"S{season} Tiers - {cfg.label(game_mode)}",
            url=cfg.player_url(player["playerId"], game_mode),
            description=f"### {player['name']} [{player['countryCode']}]",
            colour=int(f"0x{rank_data['color'][1:]}", 16),
            timestamp=dt.datetime.now(dt.UTC),
        )
        embed.set_image(url="attachment://tiers.png")

        best_tier = max(
            sorted_tiers, key=lambda kv: kv[1]["delta_sum"] / kv[1]["events"]
        )
        worst_tier = min(
            sorted_tiers, key=lambda kv: kv[1]["delta_sum"] / kv[1]["events"]
        )
        most_played = max(sorted_tiers, key=lambda kv: kv[1]["events"])
        embed.add_field(
            name="Best Tier",
            value=f"{best_tier[0]} ({best_tier[1]['delta_sum'] / best_tier[1]['events']:+.0f} avg)",  # noqa: E501
            inline=True,
        )
        embed.add_field(
            name="Worst Tier",
            value=f"{worst_tier[0]} ({worst_tier[1]['delta_sum'] / worst_tier[1]['events']:+.0f} avg)",  # noqa: E501
            inline=True,
        )
        embed.add_field(
            name="Most Played",
            value=f"{most_played[0]} ({most_played[1]['events']} events)",
            inline=True,
        )

        embed.set_footer(
            text="MKCentral Lounge",
            icon_url="https://raw.githubusercontent.com/VikeMK/Lounge-API/refs/heads/main/src/Lounge.Web/wwwroot/favicon.ico",
        )
        embed.set_thumbnail(url=rank_data["url"])

        await interaction.followup.send(embed=embed, file=file)

    @app_commands.command(
        name="fs", description=f"Show {cfg.DISPLAY_NAME} Player Performance by Format"
    )
    @app_commands.describe(
        name="Lounge name, discord id, mkc id (optional)",
        season="Season number (default: current season)",
    )
    @game_mode_option
    async def fs(
        self,
        interaction: discord.Interaction,
        name: str | None = None,
        season: int | None = int(os.getenv("CURRENT_SEASON")),
        game_mode: str | None = cfg.DEFAULT_GAME_MODE,
    ):
        if await reject_unsupported_season(interaction, season):
            return
        await interaction.response.defer()

        if name is None:
            name = str(interaction.user.id)
        player = await data_handler.fetch_player_info(name, season, game_mode)

        if player is None:
            await interaction.followup.send(
                f"Player '{name}' not found.", ephemeral=True
            )
            return

        table_events = [
            e for e in player.get("mmrChanges", []) if e.get("reason") == "Table"
        ]
        if not table_events:
            await interaction.followup.send(
                "You have to play at least 1 match to check your format stats.",
                ephemeral=True,
            )
            return

        buckets = {}
        for e in table_events:
            f = _derive_format(e.get("numTeams", 0) or 0, game_mode)
            b = buckets.setdefault(
                f,
                {
                    "events": 0,
                    "delta_sum": 0,
                    "rank_sum": 0,
                    "score_sum": 0,
                    "wins": 0,
                    "win_delta_sum": 0,
                    "loss_delta_sum": 0,
                    "losses": 0,
                    "firsts": 0,
                    "tops": 0,
                    "bottoms": 0,
                },
            )
            b["events"] += 1
            delta = e.get("mmrDelta", 0)
            rank = e.get("rank", 0)
            num_teams = e.get("numTeams", 1) or 1
            b["delta_sum"] += delta
            b["rank_sum"] += rank
            b["score_sum"] += e.get("score", 0)
            if delta > 0:
                b["wins"] += 1
                b["win_delta_sum"] += delta
            elif delta < 0:
                b["losses"] += 1
                b["loss_delta_sum"] += delta
            if rank == 1:
                b["firsts"] += 1
            if rank <= num_teams * 0.25:
                b["tops"] += 1
            if rank > num_teams * 0.75:
                b["bottoms"] += 1

        sorted_formats = sorted(
            buckets.items(),
            key=lambda kv: (
                FORMAT_ORDER.index(kv[0])
                if kv[0] in FORMAT_ORDER
                else len(FORMAT_ORDER)
            ),
        )

        format_rows = []
        for format_name, b in sorted_formats:
            n = b["events"]
            format_rows.append(
                {
                    "format": format_name,
                    "n": n,
                    "win_rate": b["wins"] / n * 100,
                    "avg_delta": b["delta_sum"] / n,
                    "total": b["delta_sum"],
                    "avg_rank": b["rank_sum"] / n,
                    "avg_score": b["score_sum"] / n,
                    "firsts": b["firsts"],
                    "tops": b["tops"],
                    "bottoms": b["bottoms"],
                }
            )

        plot_image = create_formats_plot(
            format_rows=format_rows,
            season=season,
            player_name=player["name"],
            country_code=player.get("countryCode", ""),
            game_mode=game_mode,
        )
        file = discord.File(plot_image, filename="formats.png")

        rank_data = constants.get_rank_info(player["rank"])
        embed = discord.Embed(
            title=f"S{season} Formats - {cfg.label(game_mode)}",
            url=cfg.player_url(player["playerId"], game_mode),
            description=f"### {player['name']} [{player['countryCode']}]",
            colour=int(f"0x{rank_data['color'][1:]}", 16),
            timestamp=dt.datetime.now(dt.UTC),
        )
        embed.set_image(url="attachment://formats.png")

        best_format = max(
            sorted_formats, key=lambda kv: kv[1]["delta_sum"] / kv[1]["events"]
        )
        worst_format = min(
            sorted_formats, key=lambda kv: kv[1]["delta_sum"] / kv[1]["events"]
        )
        most_played = max(sorted_formats, key=lambda kv: kv[1]["events"])
        embed.add_field(
            name="Best Format",
            value=f"{best_format[0]} ({best_format[1]['delta_sum'] / best_format[1]['events']:+.0f} avg)",  # noqa: E501
            inline=True,
        )
        embed.add_field(
            name="Worst Format",
            value=f"{worst_format[0]} ({worst_format[1]['delta_sum'] / worst_format[1]['events']:+.0f} avg)",  # noqa: E501
            inline=True,
        )
        embed.add_field(
            name="Most Played",
            value=f"{most_played[0]} ({most_played[1]['events']} events)",
            inline=True,
        )

        embed.set_footer(
            text="MKCentral Lounge",
            icon_url="https://raw.githubusercontent.com/VikeMK/Lounge-API/refs/heads/main/src/Lounge.Web/wwwroot/favicon.ico",
        )
        embed.set_thumbnail(url=rank_data["url"])

        await interaction.followup.send(embed=embed, file=file)

    @app_commands.command(
        name="scores", description=f"Show {cfg.DISPLAY_NAME} Player Score Breakdown"
    )
    @app_commands.describe(
        name="Lounge name, discord id, mkc id (optional)",
        season="Season number (default: current season)",
        tier="Filter by tier (default: all tiers)",
        last="Limit to the last N matches (default: all matches)",
        show_partner_scores="Overlay partner scores on the plot (default: No)",
    )
    @app_commands.choices(
        tier=[app_commands.Choice(name=t, value=t) for t in TIER_ORDER],
        show_partner_scores=[
            app_commands.Choice(name="Yes", value="yes"),
            app_commands.Choice(name="No", value="no"),
        ],
    )
    @game_mode_option
    async def scores(
        self,
        interaction: discord.Interaction,
        name: str | None = None,
        season: int | None = int(os.getenv("CURRENT_SEASON")),
        game_mode: str | None = cfg.DEFAULT_GAME_MODE,
        tier: str | None = None,
        last: int | None = None,
        show_partner_scores: str | None = "no",
    ):
        if await reject_unsupported_season(interaction, season):
            return
        await interaction.response.defer()

        if name is None:
            name = str(interaction.user.id)
        player = await data_handler.fetch_player_info(name, season, game_mode)

        if player is None:
            await interaction.followup.send(
                f"Player '{name}' not found.", ephemeral=True
            )
            return

        table_events = [
            e for e in player.get("mmrChanges", []) if e.get("reason") == "Table"
        ]
        # API returns most recent first; reverse so x-axis is oldest -> newest
        table_events.reverse()

        if tier is not None:
            table_events = [e for e in table_events if e.get("tier") == tier]

        if last is not None and last > 0:
            table_events = table_events[-last:]

        scores_list = [e.get("score", 0) for e in table_events]

        if len(scores_list) < 2:
            tier_msg = f" in tier {tier}" if tier else ""
            await interaction.followup.send(
                f"Not enough {game_mode} matches{tier_msg} to build a score breakdown.",
                ephemeral=True,
            )
            return

        avg_score = statistics.mean(scores_list)
        median_score = statistics.median(scores_list)
        top_score = max(scores_list)
        std_dev = statistics.stdev(scores_list)

        if last is not None and last > 0:
            label = f"Last {len(scores_list)} Matches"
        else:
            label = f"In the Last {len(scores_list)} Matches"

        show_partners = show_partner_scores == "yes"
        partner_scores_per_match = None
        partner_avg = None
        if show_partners:
            partner_scores_per_match = [
                e.get("partnerScores", []) or [] for e in table_events
            ]
            flat_partner_scores = [
                p for partners in partner_scores_per_match for p in partners
            ]
            partner_avg = (
                statistics.mean(flat_partner_scores) if flat_partner_scores else None
            )

        plot_image = create_scores_plot(
            scores=scores_list,
            average=avg_score,
            season=season,
            player_name=player["name"],
            country_code=player.get("countryCode", ""),
            game_mode=game_mode,
            tier=tier,
            label=label,
            partner_scores=partner_scores_per_match,
            partner_average=partner_avg,
        )
        file = discord.File(plot_image, filename="scores.png")

        rank_data = constants.get_rank_info(player["rank"])
        title_tier = f" | Tier: {tier}" if tier else ""
        embed = discord.Embed(
            title=f"S{season} Scores{title_tier} | {label}",
            url=cfg.player_url(player["playerId"], game_mode),
            description=f"### {player['name']} [{player['countryCode']}]",
            colour=int(f"0x{rank_data['color'][1:]}", 16),
            timestamp=dt.datetime.now(dt.UTC),
        )

        embed.add_field(name="Average Score", value=f"{avg_score:.1f}", inline=True)
        embed.add_field(name="Top Score", value=f"{top_score}", inline=True)
        embed.add_field(name="​", value="​", inline=True)

        embed.add_field(name="Median Score", value=f"{median_score:g}", inline=True)
        embed.add_field(name="Standard Deviation", value=f"{std_dev:.1f}", inline=True)
        embed.add_field(name="​", value="​", inline=True)

        embed.set_image(url="attachment://scores.png")
        embed.set_footer(
            text="MKCentral Lounge",
            icon_url="https://raw.githubusercontent.com/VikeMK/Lounge-API/refs/heads/main/src/Lounge.Web/wwwroot/favicon.ico",
        )
        embed.set_thumbnail(url=rank_data["url"])

        await interaction.followup.send(embed=embed, file=file)


async def setup(bot):
    await bot.add_cog(Breakdown(bot))
