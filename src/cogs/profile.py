import datetime as dt
from datetime import datetime

import discord
from discord import app_commands
from discord.ext import commands

import common.data_handler as data_handler
from common import game_config as cfg
from common.channel_settings import resolve_mode
from common.command_options import game_mode_option

STRIKE_DAYS = 30


class Profile(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="namelog", description="View a player's name change history"
    )
    @app_commands.describe(name="Player name, discord id, or mkc id (optional)")
    async def namelog(self, interaction: discord.Interaction, name: str | None = None):
        await interaction.response.defer()
        if name is None:
            name = str(interaction.user.id)
        game_mode = resolve_mode(interaction, None)
        player = await data_handler.fetch_player_info(
            name,
            season=cfg.current_season(game_mode),
            game_mode=game_mode,
        )

        if player is None:
            await interaction.followup.send(
                f"Player '{name}' not found.", ephemeral=True
            )
            return

        embed = discord.Embed(
            title=f"Namelog for {player['name']}",
            url=cfg.player_url(player["playerId"], game_mode),
            timestamp=dt.datetime.now(dt.UTC),
        )

        for entry in player["nameHistory"]:
            timestamp_d = datetime.fromisoformat(entry["changedOn"])
            unix_time = int(timestamp_d.timestamp())

            embed.add_field(
                name=entry["name"],
                value=f"Changed On <t:{unix_time}:s>",
                inline=False,
            )
        embed.set_footer(
            text="MKCentral Lounge",
            icon_url="https://raw.githubusercontent.com/VikeMK/Lounge-API/refs/heads/main/src/Lounge.Web/wwwroot/favicon.ico",
        )

        await interaction.followup.send(embed=embed)

    @app_commands.command(name="fc", description="Show Player Friend Code")
    @app_commands.describe(name="Player name, discord id, or mkc id (optional)")
    async def fc(self, interaction: discord.Interaction, name: str | None = None):
        await interaction.response.defer()
        if name is None:
            name = str(interaction.user.id)
        game_mode = resolve_mode(interaction, None)
        player = await data_handler.fetch_player(
            name,
            season=cfg.current_season(game_mode),
            game_mode=game_mode,
        )

        if player is None:
            await interaction.followup.send(
                f"Player '{name}' not found.", ephemeral=True
            )
            return

        embed = discord.Embed(
            title=f"Friend Code for {player['name']}",
            url=cfg.player_url(player["id"], game_mode),
            timestamp=dt.datetime.now(dt.UTC),
        )

        embed.add_field(name="Friend Code", value=player["switchFc"], inline=False)
        embed.set_footer(
            text="MKCentral Lounge",
            icon_url="https://raw.githubusercontent.com/VikeMK/Lounge-API/refs/heads/main/src/Lounge.Web/wwwroot/favicon.ico",
        )

        await interaction.followup.send(embed=embed)

    @app_commands.command(
        name="strikes",
        description=f"Show Player Strikes of the last {STRIKE_DAYS} days",
    )
    @app_commands.describe(name="Player name, discord id, or mkc id (optional)")
    @game_mode_option
    async def strikes(
        self,
        interaction: discord.Interaction,
        name: str | None = None,
        game_mode: str | None = None,
    ):
        await interaction.response.defer()
        if name is None:
            name = str(interaction.user.id)
        game_mode = resolve_mode(interaction, game_mode)
        player = await data_handler.fetch_player_info(
            name, season=cfg.current_season(game_mode), game_mode=game_mode
        )
        if player is None:
            await interaction.followup.send(
                f"Player '{name}' not found.", ephemeral=True
            )
            return

        since = dt.datetime.now(dt.UTC) - dt.timedelta(days=STRIKE_DAYS)
        times = [
            time
            for strike in data_handler.get_strikes(player)
            if (time := datetime.fromisoformat(strike["time"])) >= since
        ]
        embed = discord.Embed(
            title=f"Strikes for {player['name']} - {cfg.display_name(game_mode)}",
            url=cfg.player_url(player["playerId"], game_mode),
            description=f"{len(times)} in the last {STRIKE_DAYS} days",
            timestamp=dt.datetime.now(dt.UTC),
        )
        if times:
            dates = "\n".join(f"<t:{int(t.timestamp())}:f>" for t in times[:20])
            embed.add_field(name="Strike Dates", value=dates, inline=False)
        embed.set_footer(
            text="MKCentral Lounge",
            icon_url="https://raw.githubusercontent.com/VikeMK/Lounge-API/refs/heads/main/src/Lounge.Web/wwwroot/favicon.ico",
        )
        await interaction.followup.send(embed=embed)


async def setup(bot):
    await bot.add_cog(Profile(bot))
