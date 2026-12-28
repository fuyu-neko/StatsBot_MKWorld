import datetime as dt
import os
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import discord
from discord import app_commands
from discord.ext import commands

import common.constants as constants
import common.data_handler as data_handler
from common import game_config as cfg
from common.command_options import game_mode_option, reject_unsupported_season

# Common timezone abbreviations routed to IANA zones so DST is automatic.
# Ambiguous picks: CST -> US Central, IST -> India.
ABBREV_TO_IANA = {
    "UTC": "UTC",
    "GMT": "Etc/GMT",
    "EST": "America/New_York",
    "EDT": "America/New_York",
    "CST": "America/Chicago",
    "CDT": "America/Chicago",
    "MST": "America/Denver",
    "MDT": "America/Denver",
    "PST": "America/Los_Angeles",
    "PDT": "America/Los_Angeles",
    "AST": "America/Halifax",
    "ADT": "America/Halifax",
    "NST": "America/St_Johns",
    "NDT": "America/St_Johns",
    "AKST": "America/Anchorage",
    "AKDT": "America/Anchorage",
    "HST": "Pacific/Honolulu",
    "HDT": "Pacific/Honolulu",
    "CLT": "America/Santiago",
    "CLST": "America/Santiago",
    "BST": "Europe/London",
    "CET": "Europe/Paris",
    "CEST": "Europe/Paris",
    "IST": "Asia/Kolkata",
    "JST": "Asia/Tokyo",
    "KST": "Asia/Seoul",
    "AEST": "Australia/Sydney",
    "AEDT": "Australia/Sydney",
    "ACST": "Australia/Adelaide",
    "ACDT": "Australia/Adelaide",
    "AWST": "Australia/Perth",
    "AWDT": "Australia/Perth",
}


def _resolve_timezone(tz_str: str | None) -> tuple[str, ZoneInfo] | None:
    if not tz_str:
        return "UTC", ZoneInfo("UTC")
    upper = tz_str.upper()
    iana = ABBREV_TO_IANA.get(upper)
    if iana is None:
        return None
    try:
        return upper, ZoneInfo(iana)
    except ZoneInfoNotFoundError:
        return None


class Activity(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="dd",
        description=f"Show {cfg.DISPLAY_NAME} events played per day (last 14 days)",
    )
    @app_commands.describe(
        name="Lounge name, discord id, mkc id (optional)",
        season="Season number (default: current season)",
        timezone="Timezone abbreviation, e.g. EST, JST (default: UTC)",
    )
    @game_mode_option
    async def dd(
        self,
        interaction: discord.Interaction,
        name: str | None = None,
        season: int | None = int(os.getenv("CURRENT_SEASON")),
        game_mode: str | None = cfg.DEFAULT_GAME_MODE,
        timezone: str | None = "UTC",
    ):
        await self._activity_histogram(
            interaction, name, season, game_mode, timezone, "daily"
        )

    @app_commands.command(
        name="wd",
        description=f"Show {cfg.DISPLAY_NAME} events played per week (this season)",
    )
    @app_commands.describe(
        name="Lounge name, discord id, mkc id (optional)",
        season="Season number (default: current season)",
        timezone="Timezone abbreviation, e.g. EST, JST (default: UTC)",
    )
    @game_mode_option
    async def wd(
        self,
        interaction: discord.Interaction,
        name: str | None = None,
        season: int | None = int(os.getenv("CURRENT_SEASON")),
        game_mode: str | None = cfg.DEFAULT_GAME_MODE,
        timezone: str | None = "UTC",
    ):
        await self._activity_histogram(
            interaction, name, season, game_mode, timezone, "weekly"
        )

    @app_commands.command(
        name="md",
        description=f"Show {cfg.DISPLAY_NAME} events played per month (this season)",
    )
    @app_commands.describe(
        name="Lounge name, discord id, mkc id (optional)",
        season="Season number (default: current season)",
        timezone="Timezone abbreviation, e.g. EST, JST (default: UTC)",
    )
    @game_mode_option
    async def md(
        self,
        interaction: discord.Interaction,
        name: str | None = None,
        season: int | None = int(os.getenv("CURRENT_SEASON")),
        game_mode: str | None = cfg.DEFAULT_GAME_MODE,
        timezone: str | None = "UTC",
    ):
        await self._activity_histogram(
            interaction, name, season, game_mode, timezone, "monthly"
        )

    async def _activity_histogram(
        self,
        interaction: discord.Interaction,
        name: str | None,
        season: int | None,
        game_mode: str | None,
        timezone: str | None,
        period: str,
    ):
        if await reject_unsupported_season(interaction, season):
            return
        await interaction.response.defer()

        resolved = _resolve_timezone(timezone)
        if resolved is None:
            supported = ", ".join(sorted(ABBREV_TO_IANA))
            await interaction.followup.send(
                f"Unknown timezone '{timezone}'. Supported: {supported}.",
                ephemeral=True,
            )
            return
        tz_label, tz = resolved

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

        if period == "daily":
            cutoff_date = dt.datetime.now(tz).date() - dt.timedelta(days=14)
            buckets: dict = {}
            for e in table_events:
                local_dt = datetime.fromisoformat(e["time"]).astimezone(tz)
                d = local_dt.date()
                if d >= cutoff_date:
                    b = buckets.setdefault(d, {"count": 0, "delta": 0})
                    b["count"] += 1
                    b["delta"] += e.get("mmrDelta", 0)
            ordered = sorted(buckets.items())
            lines = []
            for d, b in ordered:
                ts = int(dt.datetime.combine(d, dt.time(0, 0), tzinfo=tz).timestamp())
                lines.append(f"<t:{ts}:d> : {b['count']} ({b['delta']:+d} MMR)")
            field_values = ["\n".join(lines)]
            empty_msg = (
                f"{player['name']} has no {game_mode} matches in the last 14 days."
            )
            title = f"S{season} Daily Data - {cfg.label(game_mode)}"
        elif period == "weekly":
            buckets = {}
            for e in table_events:
                local_dt = datetime.fromisoformat(e["time"]).astimezone(tz)
                d = local_dt.date()
                monday = d - dt.timedelta(days=d.weekday())
                sunday = monday + dt.timedelta(days=6)
                key = (monday, sunday)
                b = buckets.setdefault(key, {"count": 0, "delta": 0})
                b["count"] += 1
                b["delta"] += e.get("mmrDelta", 0)
            ordered = sorted(buckets.items(), key=lambda kv: kv[0][0])
            lines = [
                f"{monday.isoformat()}/{sunday.isoformat()}: "
                f"{b['count']} ({b['delta']:+d} MMR)"
                for (monday, sunday), b in ordered
            ]
            # A field holds up to 1024 characters, so split long seasons.
            field_values = [
                "```\n" + "\n".join(lines[i : i + 20]) + "\n```"
                for i in range(0, len(lines), 20)
            ]
            empty_msg = f"{player['name']} has no {game_mode} matches this season."
            title = f"S{season} Weekly Data - {cfg.label(game_mode)}"
        else:  # monthly
            buckets = {}
            for e in table_events:
                local_dt = datetime.fromisoformat(e["time"]).astimezone(tz)
                key = local_dt.strftime("%Y-%m")
                b = buckets.setdefault(key, {"count": 0, "delta": 0})
                b["count"] += 1
                b["delta"] += e.get("mmrDelta", 0)
            ordered = sorted(buckets.items())
            lines = [f"{ym}: {b['count']} ({b['delta']:+d} MMR)" for ym, b in ordered]
            field_values = ["\n".join(lines)]
            empty_msg = f"{player['name']} has no {game_mode} matches this season."
            title = f"S{season} Monthly Data - {cfg.label(game_mode)}"

        if not lines:
            await interaction.followup.send(empty_msg, ephemeral=True)
            return

        total = sum(b["count"] for _, b in ordered)
        total_delta = sum(b["delta"] for _, b in ordered)

        mmr = player.get("mmr")
        mmr_part = f" - {mmr} MMR" if mmr is not None else ""

        rank_data = constants.get_rank_info(player["rank"])
        embed = discord.Embed(
            title=title,
            url=cfg.player_url(player["playerId"], game_mode),
            description=f"### {player['name']} [{player['countryCode']}]{mmr_part}",
            colour=int(f"0x{rank_data['color'][1:]}", 16),
            timestamp=dt.datetime.now(dt.UTC),
        )
        for i, field_value in enumerate(field_values):
            embed.add_field(
                name=f"Events Played: {total} ({total_delta:+d} MMR)"
                if i == 0
                else "\u200b",
                value=field_value,
                inline=False,
            )
        embed.set_footer(text=f"Timezone: {tz_label} · MKCentral Lounge")
        embed.set_thumbnail(url=rank_data["url"])

        await interaction.followup.send(embed=embed)


async def setup(bot):
    await bot.add_cog(Activity(bot))
