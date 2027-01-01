import discord
from discord import app_commands
from discord.ext import commands

from common import channel_settings
from common import game_config as cfg
from common.command_options import GAME_MODE_CHOICES


@app_commands.guild_only()
class ChannelGame(
    commands.GroupCog,
    group_name="channel_game",
    group_description="The game that commands use in this channel",
):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="set", description="Set the default game here")
    @app_commands.describe(game_mode="Used when a command does not name a game")
    @app_commands.choices(game_mode=GAME_MODE_CHOICES)
    @app_commands.checks.has_permissions(manage_channels=True)
    async def set_game(self, interaction: discord.Interaction, game_mode: str):
        await interaction.response.defer()
        await channel_settings.set_mode(interaction.channel_id, game_mode)
        await interaction.followup.send(
            f"Commands in this channel now use **{cfg.choice_name(game_mode)}** "
            "by default."
        )

    @app_commands.command(name="show", description="Show the default game here")
    async def show(self, interaction: discord.Interaction):
        mode = channel_settings.resolve_mode(interaction, None)
        is_set = channel_settings.get_mode(interaction) is not None
        note = "" if is_set else " (no game is set for this channel)"
        await interaction.response.send_message(
            f"Commands in this channel use **{cfg.choice_name(mode)}** "
            f"by default{note}.",
            ephemeral=True,
        )

    @app_commands.command(name="reset", description="Remove the default game here")
    @app_commands.checks.has_permissions(manage_channels=True)
    async def reset(self, interaction: discord.Interaction):
        await interaction.response.defer()
        await channel_settings.set_mode(interaction.channel_id, None)
        mode = channel_settings.resolve_mode(interaction, None)
        await interaction.followup.send(
            f"Removed the setting. Commands in this channel use "
            f"**{cfg.choice_name(mode)}** by default."
        )


async def setup(bot):
    await bot.add_cog(ChannelGame(bot))
