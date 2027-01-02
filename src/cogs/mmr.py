import datetime as dt

import discord
from discord import app_commands
from discord.ext import commands

import common.constants as constants
import common.data_handler as data_handler
from common import game_config as cfg
from common.channel_settings import resolve_mode
from common.command_options import alias, game_mode_option, reject_unsupported_season

MAX_PLAYERS = 24  # An embed has room for 25 fields


def _base_mmr(player: dict) -> int | None:
    """The MMR that the placement gave."""
    placements = (c for c in player["mmrChanges"] if c["reason"] == "Placement")
    return next((c["newMmr"] for c in placements), None)


def _rank(player: dict) -> int | None:
    return player.get("overallRank")


def _events_played(player: dict) -> int:
    return player.get("eventsPlayed", 0)


def _names_options(func):
    func = app_commands.describe(
        names="comma-separated list of player names, discord ids, mkc ids (optional)",
        season="Season number (default: current season)",
    )(func)
    return game_mode_option(func)


class MMR(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="mmr", description="Show Player MMR")
    @app_commands.describe(
        names="comma-separated list of player names, discord ids, mkc ids (optional)",
        season="Season number (default: current season)",
    )
    @game_mode_option
    async def mmr(
        self,
        interaction: discord.Interaction,
        names: str | None = None,
        season: int | None = None,
        game_mode: str | None = None,
    ):
        game_mode = resolve_mode(interaction, game_mode)
        season = cfg.resolve_season(season, game_mode)
        if await reject_unsupported_season(interaction, season, game_mode):
            return
        # if multiple names are provided,
        # split them into a list and fetch MMR data for each player

        # If no names are provided, default to the user's ID
        if names is None:
            names = str(interaction.user.id)
        if len(names.split(",")) == 1:
            await self._show_mmr(interaction, names, season, game_mode, "current")

        else:
            await interaction.response.defer()
            embed = discord.Embed(
                title=f"S{season} MMR - {cfg.label(game_mode)}",
                timestamp=dt.datetime.now(dt.UTC),
            )

            total_mmr = 0
            total_players = 0

            name_list = [name.strip() for name in names.split(",")]
            players = await data_handler.fetch_player_infos(
                name_list, season, game_mode
            )
            for name, player in zip(name_list, players):
                # return error message if player is not found
                if player is None:
                    embed.add_field(
                        name=name,
                        value="```\nPlayer Not Found\n```",
                        inline=False,
                    )
                    continue

                # return error message if player has no MMR data
                if "mmr" not in player:
                    embed.add_field(
                        name=name, value="```\nPlacement\n```", inline=False
                    )
                    continue

                embed.add_field(
                    name=player["name"],
                    value=f"```\n{player['mmr']}\n```",
                    inline=False,
                )
                total_mmr += player["mmr"]
                total_players += 1
                continue

            average_mmr = total_mmr / total_players if total_players > 0 else 0
            embed.add_field(
                name="Average MMR",
                value=f"```\n{average_mmr:.2f}\n```",
                inline=False,
            )

            embed.set_footer(
                text="MKCentral Lounge",
                icon_url="https://raw.githubusercontent.com/VikeMK/Lounge-API/refs/heads/main/src/Lounge.Web/wwwroot/favicon.ico",
            )
            await interaction.followup.send(embed=embed)

    @app_commands.command(
        name="averagemmr",
        description="Show Player Average MMR",
    )
    @app_commands.describe(
        name="Lounge name, discord id, mkc id (optional)",
        season="Season number (default: current season)",
    )
    @game_mode_option
    async def averagemmr(
        self,
        interaction: discord.Interaction,
        name: str | None = None,
        season: int | None = None,
        game_mode: str | None = None,
    ):
        await self._show_mmr(interaction, name, season, game_mode, "average")

    @app_commands.command(
        name="peakmmr",
        description="Show Player Peak MMR",
    )
    @app_commands.describe(
        name="Lounge name, discord id, mkc id (optional)",
        season="Season number (default: current season)",
    )
    @game_mode_option
    async def peakmmr(
        self,
        interaction: discord.Interaction,
        name: str | None = None,
        season: int | None = None,
        game_mode: str | None = None,
    ):
        await self._show_mmr(interaction, name, season, game_mode, "peak")

    peak = alias(peakmmr, "peak")

    async def _show_mmr(
        self,
        interaction: discord.Interaction,
        name: str | None,
        season: int | None,
        game_mode: str | None,
        type: str,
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
                "You have to play at least 1 match to check your mmr.",
                ephemeral=True,
            )
            return

        if type == "current":
            type_name = "MMR"
            show_mmr = player.get("mmr")
            rank_name = player.get("rank")
        elif type == "average":
            type_name = "Average MMR"
            mmr_sum = 0
            for e in table_events:
                mmr_sum += e.get("newMmr", 0)
            avg_mmr = mmr_sum / len(table_events)
            rank_name = constants.get_rank(avg_mmr, season, game_mode)
            show_mmr = f"{avg_mmr:.1f}"
        elif type == "peak":
            type_name = "Peak MMR"
            show_mmr = player.get("maxMmr")
            if show_mmr is None:
                await interaction.followup.send(
                    "You have to play at least 5 match to check your Peak mmr."
                )
                return
            rank_name = constants.get_rank(show_mmr, season, game_mode)

        rank_data = constants.get_rank_info(rank_name)
        embed = discord.Embed(
            title=f"S{season} {type_name} - {cfg.label(game_mode)}",
            url=cfg.player_url(player["playerId"], game_mode),
            colour=int(f"0x{rank_data['color'][1:]}", 16),
            timestamp=dt.datetime.now(dt.UTC),
        )

        embed.add_field(
            name=player["name"], value=f"```\n{show_mmr}\n```", inline=False
        )
        embed.set_footer(
            text="MKCentral Lounge",
            icon_url="https://raw.githubusercontent.com/VikeMK/Lounge-API/refs/heads/main/src/Lounge.Web/wwwroot/favicon.ico",
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="base", description="Show Player Base (Placement) MMR")
    @_names_options
    async def base(
        self,
        interaction: discord.Interaction,
        names: str | None = None,
        season: int | None = None,
        game_mode: str | None = None,
    ):
        await self._show_values(
            interaction, names, season, game_mode, "Base MMR", _base_mmr, average=True
        )

    @app_commands.command(name="rank", description="Show Player Leaderboard Rank")
    @_names_options
    async def rank(
        self,
        interaction: discord.Interaction,
        names: str | None = None,
        season: int | None = None,
        game_mode: str | None = None,
    ):
        await self._show_values(interaction, names, season, game_mode, "Rank", _rank)

    @app_commands.command(name="events", description="Show Player Events Played")
    @_names_options
    async def events(
        self,
        interaction: discord.Interaction,
        names: str | None = None,
        season: int | None = None,
        game_mode: str | None = None,
    ):
        await self._show_values(
            interaction, names, season, game_mode, "Events Played", _events_played
        )

    async def _show_values(
        self,
        interaction: discord.Interaction,
        names: str | None,
        season: int | None,
        game_mode: str | None,
        title: str,
        get_value,
        average: bool = False,
    ):
        """One value of each player, optionally with their average."""
        game_mode = resolve_mode(interaction, game_mode)
        season = cfg.resolve_season(season, game_mode)
        if await reject_unsupported_season(interaction, season, game_mode):
            return
        name_list = [n.strip() for n in (names or "").split(",") if n.strip()]
        name_list = name_list or [str(interaction.user.id)]
        if len(name_list) > MAX_PLAYERS:
            await interaction.response.send_message(
                f"Only up to {MAX_PLAYERS} players are supported.", ephemeral=True
            )
            return
        await interaction.response.defer()

        players = await data_handler.fetch_player_infos(name_list, season, game_mode)
        if len(players) == 1 and players[0] is None:
            await interaction.followup.send(
                f"Player '{name_list[0]}' not found.", ephemeral=True
            )
            return

        embed = discord.Embed(
            title=f"S{season} {title} - {cfg.label(game_mode)}",
            timestamp=dt.datetime.now(dt.UTC),
        )
        if len(players) == 1:
            rank_data = constants.get_rank_info(players[0].get("rank", ""))
            embed.url = cfg.player_url(players[0]["playerId"], game_mode)
            embed.colour = int(rank_data["color"][1:], 16)

        values = []
        for name, player in zip(name_list, players):
            value = "Player Not Found"
            if player is not None:
                name, value = player["name"], get_value(player)
                if value is None:
                    value = "N/A"
                else:
                    values.append(value)
            embed.add_field(name=name, value=f"```\n{value}\n```", inline=False)
        if average and len(players) > 1:
            text = f"{sum(values) / len(values):.1f}" if values else "N/A"
            embed.add_field(name="Average", value=f"```\n{text}\n```", inline=False)
        embed.set_footer(
            text="MKCentral Lounge",
            icon_url="https://raw.githubusercontent.com/VikeMK/Lounge-API/refs/heads/main/src/Lounge.Web/wwwroot/favicon.ico",
        )
        await interaction.followup.send(embed=embed)


async def setup(bot):
    await bot.add_cog(MMR(bot))
