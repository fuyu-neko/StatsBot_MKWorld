import asyncio
import logging
import os
import sqlite3

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

from API import get_lounge
from API.get_lounge import LoungeAPIError
from common import channel_settings
from common import game_config as cfg

load_dotenv()

if os.getenv("DEBUG_MODE", "False").lower() == "true":
    logging.basicConfig(level=logging.DEBUG)
else:
    logging.basicConfig(level=logging.INFO)
logging.getLogger("discord").setLevel(logging.INFO)
logging.getLogger("matplotlib").setLevel(logging.INFO)

cogs = [
    "cogs.activity",
    "cogs.breakdown",
    "cogs.compare",
    "cogs.matches",
    "cogs.mmr",
    "cogs.profile",
    "cogs.rankings",
    "cogs.settings",
    "cogs.staff",
    "cogs.stats",
    "cogs.tables",
]


class StatsBot(commands.AutoShardedBot):
    def __init__(self):
        # command_prefix is required by commands.Bot; unused since all commands are slash commands.
        super().__init__(
            command_prefix=commands.when_mentioned,
            # Messages and reactions are not needed for slash commands.
            intents=discord.Intents(guilds=True),
            max_messages=None,
            # Names and lineups come from users and must not ping anyone.
            allowed_mentions=discord.AllowedMentions.none(),
        )

    async def close(self) -> None:
        await get_lounge.close()
        await super().close()

    async def on_ready(self):
        logging.info(f"Logged in as {self.user} (ID: {self.user.id})")
        logging.info("------")

    async def setup_hook(self) -> None:
        await self.tree.sync()


bot = StatsBot()


@bot.tree.error
async def on_app_command_error(
    interaction: discord.Interaction,
    error: app_commands.AppCommandError,
):
    if isinstance(error, app_commands.MissingAnyRole):
        msg = "You don't have the required role to execute this command."
    elif isinstance(error, app_commands.MissingPermissions):
        permissions = ", ".join(error.missing_permissions).replace("_", " ")
        msg = f"You need this permission to use the command: {permissions}."
    elif isinstance(error, app_commands.NoPrivateMessage):
        msg = "This command cannot be used in private messages."
    elif isinstance(error, app_commands.CheckFailure):
        msg = "You don't meet the requirements to execute this command."
    elif isinstance(getattr(error, "original", None), LoungeAPIError):
        logging.warning(f"Lounge API error: {error.original}")
        msg = "The Lounge API is not responding. Please try again later."
    else:
        cmd_name = interaction.command.name if interaction.command else "?"
        logging.error(
            f"App command error in /{cmd_name} "
            f"by {interaction.user} (id={interaction.user.id}) "
            f"in guild={interaction.guild_id}",
            exc_info=error,
        )
        msg = "An unexpected error occurred. Please try again later."
    if interaction.response.is_done():
        await interaction.followup.send(msg, ephemeral=True)
    else:
        await interaction.response.send_message(msg, ephemeral=True)


def get_bot_token() -> str:
    env = os.getenv("ENVIRONMENT", "staging").lower()
    if env not in ("staging", "production"):
        raise RuntimeError(
            f"ENVIRONMENT must be 'staging' or 'production', got '{env}'"
        )
    token_key = f"DISCORD_BOT_TOKEN_{env.upper()}"
    token = os.getenv(token_key)
    if not token:
        raise RuntimeError(f"{token_key} is not set in environment")
    seasons = ", ".join(
        f"{cfg.display_name(mode)} season {cfg.current_season(mode)}"
        for mode in ("24p", "mk8dx")
    )
    logging.info(f"Starting bot in {env.upper()} mode ({seasons})")
    return token


async def main():
    try:
        channel_settings.load()
    except (OSError, sqlite3.Error):
        # The commands still work, only with the default game everywhere.
        logging.exception("Could not load the channel settings")
    async with bot:
        for extension in cogs:
            await bot.load_extension(extension)
        await bot.start(get_bot_token())


if __name__ == "__main__":
    asyncio.run(main())
