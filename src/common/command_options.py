import discord
from discord import app_commands

from common import constants
from common import game_config as cfg

# Values of the ``style`` option
CLASSIC = "classic"
CARD = "card"


def style_option(func):
    func = app_commands.describe(
        style="Classic, or Card to get a single image (default: Classic)"
    )(func)
    return app_commands.choices(
        style=[
            app_commands.Choice(name="Classic", value=CLASSIC),
            app_commands.Choice(name="Card", value=CARD),
        ]
    )(func)


GAME_MODE_CHOICES = [
    app_commands.Choice(name=cfg.choice_name(mode), value=mode)
    for mode in cfg.GAME_MODES
]


def game_mode_option(func=None, *, description: str | None = None):
    def decorator(inner):
        inner = app_commands.describe(
            game_mode=description or "Game mode (default: the setting of this channel)"
        )(inner)
        return app_commands.choices(game_mode=GAME_MODE_CHOICES)(inner)

    return decorator(func) if func is not None else decorator


def alias(command: app_commands.Command, name: str) -> app_commands.Command:
    """Register a command under a second name, which Discord cannot do itself."""
    return app_commands.Command(
        name=name, description=f"Same as /{command.name}", callback=command.callback
    )


async def reject_unsupported_season(
    interaction: discord.Interaction, season: int, game_mode: str
) -> bool:
    min_season = constants.min_season(game_mode)
    if season >= min_season:
        return False

    message = (
        f"{cfg.display_name(game_mode)} stats are only available from "
        f"Season {min_season} onwards."
    )
    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)
    return True
