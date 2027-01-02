import datetime as dt
import logging
from datetime import datetime

import discord
from discord import app_commands
from discord.ext import commands

import common.constants as constants
import common.data_handler as data_handler
from common import game_config as cfg
from common.channel_settings import resolve_mode
from common.command_options import (
    CARD,
    CLASSIC,
    game_mode_option,
    reject_unsupported_season,
    style_option,
)
from common.formats import decimal_or_na, player_heading
from common.match_filter import PartnerNotFound, build_filter, filter_options
from common.plotting import create_plot, create_streak_plot, draw
from common.stats_card import create_stats_card


async def _build_card_message(player, season, game_mode, events, period):
    """Arguments for sending the card, or None if it could not be drawn."""
    try:
        image = await create_stats_card(player, season, game_mode, events, period)
    except Exception:
        logging.exception(f"Could not draw the stats card for {player['name']}")
        return None
    view = discord.ui.View()
    url = cfg.player_url(player["playerId"], game_mode)
    view.add_item(discord.ui.Button(label="Lounge profile", url=url))
    description = (
        f"S{season} {cfg.label(game_mode)} stats for {player['name']}: "
        f"{player['mmr']} MMR, {player['rank']}"
    )
    file = discord.File(image, filename="stats_card.png", description=description)
    return {"file": file, "view": view}


class Stats(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="stats", description="Show Player Stats")
    @app_commands.describe(
        name="Lounge name, discord ids, mkc ids (optional)",
        season="Season number (default: current season)",
        last="Only show stats for the last N matches",
    )
    @style_option
    @filter_options
    @game_mode_option
    async def stats(
        self,
        interaction: discord.Interaction,
        name: str | None = None,
        season: int | None = None,
        game_mode: str | None = None,
        last: int | None = None,
        style: str = CLASSIC,
        tier: str | None = None,
        format: str | None = None,
        partner: str | None = None,
    ):
        newest = last if last is not None and last > 0 else None
        await self._show_stats(
            interaction, name, season, game_mode, style, tier, format, partner,
            newest=newest,
        )  # fmt: skip

    @app_commands.command(
        name="first", description="Show Player Stats of the first matches of a season"
    )
    @app_commands.describe(
        matches="Number of matches",
        name="Lounge name, discord ids, mkc ids (optional)",
        season="Season number (default: current season)",
    )
    @style_option
    @filter_options
    @game_mode_option
    async def first(
        self,
        interaction: discord.Interaction,
        matches: app_commands.Range[int, 1],
        name: str | None = None,
        season: int | None = None,
        game_mode: str | None = None,
        style: str = CLASSIC,
        tier: str | None = None,
        format: str | None = None,
        partner: str | None = None,
    ):
        await self._show_stats(
            interaction, name, season, game_mode, style, tier, format, partner,
            oldest=matches,
        )  # fmt: skip

    async def _show_stats(
        self,
        interaction: discord.Interaction,
        name: str | None,
        season: int | None,
        game_mode: str | None,
        style: str,
        tier: str | None,
        format: str | None,
        partner: str | None,
        newest: int | None = None,
        oldest: int | None = None,
    ):
        """Show the whole season, or only the matches that fit the options.

        ``newest`` and ``oldest`` keep that many of the matches that fit.
        """
        game_mode = resolve_mode(interaction, game_mode)
        season = cfg.resolve_season(season, game_mode)
        if await reject_unsupported_season(interaction, season, game_mode):
            return
        await interaction.response.defer()

        if name is None:
            name = str(interaction.user.id)
        player = await data_handler.fetch_player_info(name, season, game_mode)

        # check if player exists
        if player is None:
            await interaction.followup.send(
                f"Player '{name}' not found.",
                ephemeral=True,
            )
            return

        # check if player has event history
        if len(player["mmrChanges"]) <= 1:
            await interaction.followup.send(
                "You have to play at least 1 match to check your stats.",
                ephemeral=True,
            )
            return

        try:
            matches = await build_filter(season, game_mode, tier, format, partner)
        except PartnerNotFound:
            await interaction.followup.send(
                f"Player '{partner}' not found.", ephemeral=True
            )
            return

        # Newest first. None stands for the whole season.
        chosen, labels = None, []
        if matches or newest or oldest:
            chosen = matches.apply(data_handler.get_table_events(player))
            if newest:
                chosen = chosen[:newest]
            elif oldest:
                chosen = chosen[-oldest:]
            if not chosen:
                await interaction.followup.send(
                    "No matches found for these options.", ephemeral=True
                )
                return
            count = len(chosen)
            span = "Last " if newest else "First " if oldest else ""
            plural = "" if count == 1 else "es"
            period = " · ".join([f"{span}{count} match{plural}", *matches.labels])
            labels = [f"{span}{count}"] if span else []
            labels += matches.labels
        else:
            period = None

        # Fall back to the classic style if there is nothing to draw or it fails
        if style == CARD and data_handler.get_table_events(player):
            message = await _build_card_message(
                player, season, game_mode, chosen, period
            )
            if message:
                await interaction.followup.send(**message)
                return

        rank_data = constants.get_rank_info(player["rank"])
        mmr_changes = list(reversed(player["mmrChanges"]))
        BLANK = ("​", "​")

        if chosen is not None:
            table_events = chosen[::-1]
            start_mmr = table_events[0]["newMmr"] - table_events[0]["mmrDelta"]
            mmr_history = [start_mmr] + [e["newMmr"] for e in table_events]
            n = len(table_events)
            scores = [e.get("score", 0) for e in table_events]
            deltas = [e.get("mmrDelta", 0) for e in table_events]
            wins = sum(1 for d in deltas if d > 0)
            losses = sum(1 for d in deltas if d < 0)
            net_delta = sum(deltas)
            no_sq_scores = [
                e.get("score", 0) for e in table_events if e.get("tier") != "SQ"
            ]
            flat_partner = [
                p for e in table_events for p in (e.get("partnerScores") or [])
            ]
            title_suffix = "".join(f" · {label}" for label in labels)
            fields = [
                # The first matches are about that time, not about today
                ("MMR", str(mmr_history[-1] if oldest else player["mmr"])),
                ("Peak MMR", str(max(e.get("newMmr", 0) for e in table_events))),
                ("Events Played", str(n)),
                ("Win Rate", f"{wins / n * 100:.1f}%"),
                ("W/L Record", f"{wins}W-{losses}L（{net_delta:+d}）"),
                BLANK,
                ("Avg. Score", f"{sum(scores) / n:.1f}"),
                ("Largest Gain", str(max(deltas))),
                BLANK,
                (
                    "Avg. Score (No SQ)",
                    f"{sum(no_sq_scores) / len(no_sq_scores):.1f}"
                    if no_sq_scores
                    else "N/A",
                ),
                (
                    "Partner Avg.",
                    f"{sum(flat_partner) / len(flat_partner):.1f}"
                    if flat_partner
                    else "N/A",
                ),
                BLANK,
            ]
        else:
            mmr_history = [change["newMmr"] for change in mmr_changes]
            title_suffix = ""
            fields = [
                ("MMR", str(player["mmr"])),
                ("Peak MMR", str(player.get("maxMmr", "N/A"))),
                ("Events Played", str(player["eventsPlayed"])),
                ("Win Rate", f"{player['winRate'] * 100:.1f}%"),
                (
                    "Last 10 Matches",
                    f"{player['winLossLastTen']}（{player['gainLossLastTen']}）",
                ),
                BLANK,
                ("Avg. Score", f"{player['averageScore']:.1f}"),
                ("Avg. Score Last10", f"{player['averageLastTen']:.1f}"),
                ("Largest Gain", str(player.get("largestGain", "N/A"))),
                ("Avg. Score (No SQ)", decimal_or_na(player.get("noSQAverageScore"))),
                (
                    "Avg. Score Last10 (No SQ)",
                    decimal_or_na(player.get("noSQAverageLastTen")),
                ),
                (
                    "Partner Avg.",
                    f"{player['partnerAverage']:.1f}"
                    if "partnerAverage" in player
                    else "N/A",
                ),
            ]

        plot_image = await draw(
            create_plot,
            mmr_history,
            season=season,
            player_name=player["name"],
            game_mode=game_mode,
        )
        file = discord.File(plot_image, filename="mmr_chart.png")

        embed = discord.Embed(
            title=f"S{season} Stats{title_suffix} - {cfg.label(game_mode)}",
            url=cfg.player_url(player["playerId"], game_mode),
            description=player_heading(player),
            colour=int(f"0x{rank_data['color'][1:]}", 16),
            timestamp=dt.datetime.now(dt.UTC),
        )
        embed.set_image(url="attachment://mmr_chart.png")
        for name, value in fields:
            embed.add_field(name=name, value=value, inline=True)
        embed.set_footer(
            text="MKCentral Lounge",
            icon_url="https://raw.githubusercontent.com/VikeMK/Lounge-API/refs/heads/main/src/Lounge.Web/wwwroot/favicon.ico",
        )
        embed.set_thumbnail(url=rank_data["url"])

        await interaction.followup.send(embed=embed, file=file)

    @app_commands.command(name="streak", description="Show Player Win/Loss Streaks")
    @app_commands.describe(
        name="Lounge name, discord id, mkc id (optional)",
        season="Season number (default: current season)",
    )
    @game_mode_option
    async def streak(
        self,
        interaction: discord.Interaction,
        name: str | None = None,
        season: int | None = None,
        game_mode: str | None = None,
    ):
        game_mode = resolve_mode(interaction, game_mode)
        season = cfg.resolve_season(season, game_mode)
        if await reject_unsupported_season(interaction, season, game_mode):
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

        table_events = data_handler.get_table_events(player)
        if not table_events:
            await interaction.followup.send(
                f"{player['name']} has no {cfg.short_label(game_mode)} matches in S{season}.",
                ephemeral=True,
            )
            return

        # API returns newest-first; we want oldest-first for streak walks
        chronological = sorted(table_events, key=lambda e: e["time"])

        def sign(d: int) -> int:
            return 1 if d > 0 else (-1 if d < 0 else 0)

        # Current streak: walk newest -> oldest while the sign holds
        latest_sign = sign(chronological[-1].get("mmrDelta", 0))
        cur_count = 0
        cur_delta = 0
        if latest_sign != 0:
            for e in reversed(chronological):
                if sign(e.get("mmrDelta", 0)) != latest_sign:
                    break
                cur_count += 1
                cur_delta += e.get("mmrDelta", 0)

        # Longest run for a given sign across the whole season
        def longest_run(target: int) -> dict:
            best = {"count": 0, "delta": 0, "start": None, "end": None}
            run_count = 0
            run_delta = 0
            run_start = None
            run_end = None
            for e in chronological:
                d = e.get("mmrDelta", 0)
                if sign(d) == target:
                    if run_count == 0:
                        run_start = e.get("time")
                    run_count += 1
                    run_delta += d
                    run_end = e.get("time")
                else:
                    if run_count > best["count"]:
                        best = {
                            "count": run_count,
                            "delta": run_delta,
                            "start": run_start,
                            "end": run_end,
                        }
                    run_count = 0
                    run_delta = 0
                    run_start = None
                    run_end = None
            if run_count > best["count"]:
                best = {
                    "count": run_count,
                    "delta": run_delta,
                    "start": run_start,
                    "end": run_end,
                }
            return best

        longest_win = longest_run(1)
        longest_loss = longest_run(-1)

        # The current run is part of the season, so longest_*['count'] already
        # includes it. Equality means the active run *is* the season longest.
        win_active = (
            cur_count > 0 and latest_sign == 1 and cur_count >= longest_win["count"]
        )
        loss_active = (
            cur_count > 0 and latest_sign == -1 and cur_count >= longest_loss["count"]
        )

        def fmt_date_range(
            start: str | None, end: str | None, active: bool = False
        ) -> str:
            if start is None:
                return ""
            s = int(datetime.fromisoformat(start).timestamp())
            if active:
                return f"<t:{s}:d> – active"
            if end is None:
                return ""
            e = int(datetime.fromisoformat(end).timestamp())
            if s == e:
                return f"<t:{s}:d>"
            return f"<t:{s}:d> – <t:{e}:d>"

        if cur_count == 0:
            cur_label = "No active streak"
            cur_value = "Last match was a tie."
        else:
            kind = "Win" if latest_sign == 1 else "Loss"
            cur_label = f"Current {kind} Streak"
            cur_noun = "match" if cur_count == 1 else "matches"
            cur_value = f"```\n{cur_count} {cur_noun} ({cur_delta:+d} MMR)\n```"

        win_noun = "match" if longest_win["count"] == 1 else "matches"
        win_value = (
            f"```\n{longest_win['count']} {win_noun} ({longest_win['delta']:+d} MMR)\n```"
            if longest_win["count"] > 0
            else "```\nNone\n```"
        )
        win_range = fmt_date_range(
            longest_win["start"], longest_win["end"], active=win_active
        )

        loss_noun = "match" if longest_loss["count"] == 1 else "matches"
        loss_value = (
            f"```\n{longest_loss['count']} {loss_noun} ({longest_loss['delta']:+d} MMR)\n```"  # noqa: E501
            if longest_loss["count"] > 0
            else "```\nNone\n```"
        )
        loss_range = fmt_date_range(
            longest_loss["start"], longest_loss["end"], active=loss_active
        )

        # Last-N strip: newest on the right, oldest on the left
        last_n = chronological[-10:]
        # Cells in the visual strip that belong to the active streak
        strip_streak_count = min(cur_count, len(last_n))

        plot_image = await draw(
            create_streak_plot,
            events=last_n,
            current_streak_count=strip_streak_count,
            season=season,
            player_name=player["name"],
            country_code=player.get("countryCode", ""),
            game_mode=game_mode,
            mmr=player.get("mmr"),
        )
        file = discord.File(plot_image, filename="streak.png")

        rank_data = constants.get_rank_info(player["rank"])
        mmr_suffix = f" · {player['mmr']} MMR" if player.get("mmr") is not None else ""
        embed = discord.Embed(
            title=f"S{season} Streaks - {cfg.label(game_mode)}",
            url=cfg.player_url(player["playerId"], game_mode),
            description=player_heading(player, mmr_suffix),
            colour=int(f"0x{rank_data['color'][1:]}", 16),
            timestamp=dt.datetime.now(dt.UTC),
        )
        embed.set_image(url="attachment://streak.png")
        embed.add_field(name=cur_label, value=cur_value, inline=False)
        embed.add_field(
            name="Longest Win Streak",
            value=win_value + (win_range if win_range else ""),
            inline=True,
        )
        embed.add_field(
            name="Longest Loss Streak",
            value=loss_value + (loss_range if loss_range else ""),
            inline=True,
        )
        embed.set_footer(
            text="MKCentral Lounge",
            icon_url="https://raw.githubusercontent.com/VikeMK/Lounge-API/refs/heads/main/src/Lounge.Web/wwwroot/favicon.ico",
        )
        embed.set_thumbnail(url=rank_data["url"])

        await interaction.followup.send(embed=embed, file=file)


async def setup(bot):
    await bot.add_cog(Stats(bot))
