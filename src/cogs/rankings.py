import datetime as dt
import os

import discord
from discord import app_commands
from discord.ext import commands

from API import get_lounge as api
from common import game_config as cfg
from common.channel_settings import resolve_mode
from common.command_options import game_mode_option, reject_unsupported_season
from common.plotting import create_overall_plot, draw

PAGE_SIZE = 10
FAVICON = "https://raw.githubusercontent.com/VikeMK/Lounge-API/refs/heads/main/src/Lounge.Web/wwwroot/favicon.ico"


class Rankings(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="leaderboard", description="Show the top players")
    @app_commands.describe(
        season="Season number (default: current season)",
        page=f"Page of {PAGE_SIZE} players (default: 1)",
    )
    @game_mode_option
    async def leaderboard(
        self,
        interaction: discord.Interaction,
        season: int | None = None,
        game_mode: str | None = None,
        page: app_commands.Range[int, 1, 10000] = 1,
    ):
        game_mode = resolve_mode(interaction, game_mode)
        season = cfg.resolve_season(season, game_mode)
        if await reject_unsupported_season(interaction, season, game_mode):
            return
        await interaction.response.defer()

        board = await api.fetch_leaderboard(
            season, game_mode, skip=(page - 1) * PAGE_SIZE, page_size=PAGE_SIZE
        )
        # Players without matches are listed last, without a rank.
        players = [p for p in (board or {}).get("data", []) if "overallRank" in p]
        if not players:
            await interaction.followup.send(
                f"No ranked players found for S{season} {cfg.label(game_mode)}"
                + (f" on page {page}." if page > 1 else "."),
                ephemeral=True,
            )
            return

        embed = discord.Embed(
            title=f"S{season} Leaderboard - {cfg.label(game_mode)}",
            url=f"{os.getenv('WEBSITE_URL')}/{cfg.game_of(game_mode)}/Leaderboard",
            description="\n".join(
                f"**{p['overallRank']}.** "
                f"[{discord.utils.escape_markdown(p['name'])}]"
                f"({cfg.player_url(p['id'], game_mode)}) — {p['mmr']}"
                for p in players
            ),
            colour=0x1DA3DD,
            timestamp=dt.datetime.now(dt.UTC),
        )
        embed.set_footer(text="MKCentral Lounge", icon_url=FAVICON)
        await interaction.followup.send(embed=embed)

    @app_commands.command(
        name="overallinfo", description="Show how the players of a season are ranked"
    )
    @app_commands.describe(season="Season number (default: current season)")
    @game_mode_option
    async def overallinfo(
        self,
        interaction: discord.Interaction,
        season: int | None = None,
        game_mode: str | None = None,
    ):
        game_mode = resolve_mode(interaction, game_mode)
        season = cfg.resolve_season(season, game_mode)
        if await reject_unsupported_season(interaction, season, game_mode):
            return
        await interaction.response.defer()

        stats = await api.fetch_season_stats(season, game_mode)
        if not stats or not stats.get("totalPlayers"):
            await interaction.followup.send(
                f"No players found for S{season} {cfg.label(game_mode)}.",
                ephemeral=True,
            )
            return

        divisions = [(d["tier"], d["count"]) for d in stats["divisionData"]]
        plot_image = await draw(
            create_overall_plot, divisions, season=season, game_mode=game_mode
        )
        embed = discord.Embed(
            title=f"S{season} Overall Info - {cfg.label(game_mode)}",
            colour=0x0084FF,
            timestamp=dt.datetime.now(dt.UTC),
        )
        embed.add_field(name="Total Players", value=f"{stats['totalPlayers']:,}")
        embed.add_field(name="Total Mogis", value=f"{stats['totalMogis']:,}")
        embed.add_field(name="​", value="​")
        embed.add_field(name="Average MMR", value=f"{stats['averageMmr']:,}")
        embed.add_field(name="Median MMR", value=f"{stats['medianMmr']:,}")
        embed.add_field(name="​", value="​")
        embed.set_image(url="attachment://overall.png")
        embed.set_footer(text="MKCentral Lounge", icon_url=FAVICON)
        file = discord.File(plot_image, filename="overall.png")
        await interaction.followup.send(embed=embed, file=file)


async def setup(bot):
    await bot.add_cog(Rankings(bot))
