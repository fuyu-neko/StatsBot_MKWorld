import discord
from discord import app_commands
from discord.ext import commands

from API import get_lounge as api
from common.lineup import TABLE_LENGTH_LIMIT, empty_table, submit_text


async def _send_empty_table(interaction: discord.Interaction, text: str) -> None:
    table = empty_table(text)
    if table is None or len(table) > TABLE_LENGTH_LIMIT:
        await interaction.response.send_message(
            "Could not find a lineup. Use a `!scoreboard` command, a room post "
            "or names separated by commas.",
            ephemeral=True,
        )
        return
    await interaction.response.send_message(table)


@app_commands.context_menu(name="Make table")
async def make_table_menu(interaction: discord.Interaction, message: discord.Message):
    await _send_empty_table(interaction, message.content)


class Tables(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.tree.add_command(make_table_menu)

    async def cog_unload(self) -> None:
        self.bot.tree.remove_command(make_table_menu.name, type=make_table_menu.type)

    @app_commands.command(
        name="lt", description="Make an empty table to submit from a lineup"
    )
    @app_commands.describe(
        lineup="A !scoreboard command, a room post or names separated by commas"
    )
    async def lt(self, interaction: discord.Interaction, lineup: str):
        await _send_empty_table(interaction, lineup)

    @app_commands.command(
        name="maketable", description="Show a match as a table to submit again"
    )
    @app_commands.describe(table_id="Table ID")
    async def maketable(self, interaction: discord.Interaction, table_id: int):
        await interaction.response.defer()
        table = await api.fetch_table(table_id)
        if table is None:
            await interaction.followup.send(
                f"Table ID '{table_id}' not found.", ephemeral=True
            )
            return
        players = [
            (score["playerName"], score["score"])
            for team in table["teams"]
            for score in team["scores"]
        ]
        size = table["numPlayers"] // table["numTeams"]
        await interaction.followup.send(submit_text(players, size, table["tier"]))


async def setup(bot):
    await bot.add_cog(Tables(bot))
