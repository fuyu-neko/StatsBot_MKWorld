import asyncio
import datetime as dt
import os
from datetime import datetime

import discord
from discord import app_commands
from discord.ext import commands

import API.get_lounge as api
import common.data_handler as data_handler
from common import game_config as cfg
from common.calculation import MmrDataError, calc_mmr_deltas
from common.channel_settings import resolve_mode
from common.command_options import alias, game_mode_option
from common.predict import parse_room, predict_deltas


class Matches(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="lastmatch",
        description="Show Player Last Verified Match",
    )
    @app_commands.describe(
        name="Lounge name, discord id, mkc id (optional)",
    )
    @game_mode_option(
        description="Game mode (default: most recent across the modes of the game)"
    )
    async def lastmatch(
        self,
        interaction: discord.Interaction,
        name: str | None = None,
        game_mode: str | None = None,
    ):
        await interaction.response.defer()
        if name is None:
            name = str(interaction.user.id)

        modes = (
            [game_mode]
            if game_mode is not None
            else cfg.modes_of_same_game(resolve_mode(interaction, None))
        )

        candidates = []
        player_name_for_error = name
        mode_players = await asyncio.gather(
            *(
                data_handler.fetch_player_info(name, cfg.current_season(mode), mode)
                for mode in modes
            )
        )
        for mode_player in mode_players:
            if mode_player is None:
                continue
            player_name_for_error = mode_player["name"]
            for event in data_handler.get_table_events(mode_player):
                details = await api.fetch_table(table_id=event["changeId"])
                if details is None or "verifiedOn" not in details:
                    continue
                candidates.append((mode_player, event, details))
                break

        if not candidates:
            await interaction.followup.send(
                f"No verified matches found for {player_name_for_error}.",
                ephemeral=True,
            )
            return

        player, last_event, table_details = max(
            candidates,
            key=lambda c: datetime.fromisoformat(c[2]["createdOn"]),
        )

        page_url = cfg.table_url(
            table_details["id"], cfg.mode_from_api(table_details.get("game"))
        )

        embed = discord.Embed(
            title=f"Table ID: {last_event['changeId']}", url=page_url, colour=0x1DA3DD
        )
        embed.add_field(name="Table ID", value=table_details["id"], inline=True)
        embed.add_field(name="Format", value=table_details["format"], inline=True)
        embed.add_field(name="Tier", value=table_details["tier"], inline=True)

        timestamp_d1 = datetime.fromisoformat(table_details["createdOn"])
        unix_time1 = int(timestamp_d1.timestamp())

        embed.add_field(
            name="Created On", value=f"Changed On <t:{unix_time1}:s>", inline=False
        )

        if "verifiedOn" in table_details:
            timestamp_d2 = datetime.fromisoformat(table_details["verifiedOn"])
            unix_time2 = int(timestamp_d2.timestamp())

            embed.add_field(
                name="Verified On", value=f"Changed On <t:{unix_time2}:s>", inline=False
            )
        else:
            embed.add_field(name="Verified On", value="Unverified", inline=False)

        mmr_message = "```\n"
        names = []
        old_mmrs = []
        new_mmrs = []
        deltas = []
        for team in table_details["teams"]:
            for player in team["scores"]:
                names.append(player["playerName"])
                old_mmrs.append(player["prevMmr"])
                new_mmrs.append(player["newMmr"])
                deltas.append(player["delta"])
        len_names = max(map(len, names))
        len_old_mmrs = len(str(max(old_mmrs)))
        len_new_mmrs = len(str(max(new_mmrs)))
        len_deltas = len(str(max(deltas)))
        for i in range(len(names)):
            mmr_message += f"{names[i].ljust(len_names)}: {str(old_mmrs[i]).ljust(len_old_mmrs)} --> {str(new_mmrs[i]).ljust(len_new_mmrs)} ({str(deltas[i]).rjust(len_deltas)})\n"  # noqa: E501
        mmr_message += "```"

        embed.add_field(name="MMR Changes", value=mmr_message, inline=True)

        embed.set_image(
            url=os.getenv("WEBSITE_URL") + f"/TableImage/{last_event['changeId']}.png"
        )
        await interaction.followup.send(embed=embed)

    lm = alias(lastmatch, "lm")

    @app_commands.command(name="table", description="Show Match Details")
    @app_commands.describe(table_id="Table ID")
    async def table(self, interaction: discord.Interaction, table_id: str):
        await interaction.response.defer()
        table_details = await api.fetch_table(table_id=table_id)
        if table_details is None:
            await interaction.followup.send("Table not found!", ephemeral=True)
            return

        page_url = cfg.table_url(table_id, cfg.mode_from_api(table_details.get("game")))
        embed = discord.Embed(
            title=f"Table ID: {table_id}", url=page_url, colour=0x1DA3DD
        )
        embed.add_field(name="Table ID", value=table_details["id"], inline=True)
        embed.add_field(name="Format", value=table_details["format"], inline=True)
        embed.add_field(name="Tier", value=table_details["tier"], inline=True)

        timestamp_d1 = datetime.fromisoformat(table_details["createdOn"])
        unix_time1 = int(timestamp_d1.timestamp())

        embed.add_field(
            name="Created On", value=f"Changed On <t:{unix_time1}:s>", inline=False
        )

        is_verified = "verifiedOn" in table_details

        if is_verified:
            timestamp_d2 = datetime.fromisoformat(table_details["verifiedOn"])
            unix_time2 = int(timestamp_d2.timestamp())

            embed.add_field(
                name="Verified On", value=f"Changed On <t:{unix_time2}:s>", inline=False
            )
        else:
            embed.add_field(
                name="Verified On",
                value="Unverified — MMR changes shown are expected values and may differ from the final result.",  # noqa: E501
                inline=False,
            )
        try:
            calced_deltas = None if is_verified else calc_mmr_deltas(table_details)
        except MmrDataError as e:
            embed.add_field(name="Expected MMR Changes", value=str(e), inline=True)
            embed.set_image(url=f"{os.getenv('WEBSITE_URL')}/TableImage/{table_id}.png")
            await interaction.followup.send(embed=embed)
            return

        mmr_message = "```\n"
        names = []
        old_mmrs = []
        new_mmrs = []
        deltas = []
        for i, team in enumerate(table_details["teams"]):
            for player in team["scores"]:
                names.append(player["playerName"])
                old_mmrs.append(player["prevMmr"])
                if is_verified:
                    new_mmrs.append(player["newMmr"])
                    deltas.append(player["delta"])
                else:
                    new_mmrs.append(max(0, player["prevMmr"] + calced_deltas[i]))
                    deltas.append(calced_deltas[i])
        len_names = max(map(len, names))
        len_old_mmrs = len(str(max(old_mmrs)))
        len_new_mmrs = len(str(max(new_mmrs)))
        len_deltas = len(str(max(deltas)))
        for i in range(len(names)):
            mmr_message += f"{names[i].ljust(len_names)}: {str(old_mmrs[i]).ljust(len_old_mmrs)} --> {str(new_mmrs[i]).ljust(len_new_mmrs)} ({str(deltas[i]).rjust(len_deltas)})\n"  # noqa: E501
        mmr_message += "```"

        embed.add_field(
            name="MMR Changes" if is_verified else "Expected MMR Changes",
            value=mmr_message,
            inline=True,
        )
        embed.set_image(
            url=(os.getenv("WEBSITE_URL") + f"/TableImage/{table_details['id']}.png")
        )

        await interaction.followup.send(embed=embed)

    @app_commands.command(name="calc", description="Calculate Expected MMR changes")
    @app_commands.describe(table_id="Table ID for the match")
    async def calc(self, interaction: discord.Interaction, table_id: str):
        await interaction.response.defer()
        table_details = await api.fetch_table(table_id=table_id)
        if table_details is None:
            await interaction.followup.send("Table not found!", ephemeral=True)
            return

        try:
            calced_deltas = calc_mmr_deltas(table_details)
        except MmrDataError as e:
            await interaction.followup.send(str(e), ephemeral=True)
            return

        mmr_message = "```\n"
        names = []
        old_mmrs = []
        new_mmrs = []
        deltas = []
        for i, team in enumerate(table_details["teams"]):
            for player in team["scores"]:
                names.append(player["playerName"])
                old_mmrs.append(player["prevMmr"])
                new_mmrs.append(max(0, player["prevMmr"] + calced_deltas[i]))
                deltas.append(calced_deltas[i])
        len_names = max(map(len, names))
        len_old_mmrs = len(str(max(old_mmrs)))
        len_new_mmrs = len(str(max(new_mmrs)))
        len_deltas = len(str(max(deltas)))
        for i in range(len(names)):
            if (
                i % (table_details["numPlayers"] / table_details["numTeams"]) == 0
                and table_details["numPlayers"] != table_details["numTeams"]
                and i != 0
            ):
                mmr_message += "\n"
            mmr_message += f"{names[i].ljust(len_names)}: {str(old_mmrs[i]).ljust(len_old_mmrs)} --> {str(new_mmrs[i]).ljust(len_new_mmrs)} ({str(deltas[i]).rjust(len_deltas)})\n"  # noqa: E501
        mmr_message += "```"

        embed = discord.Embed(
            title=f"Expected MMR Changes for Table ID: {table_id}",
            url=cfg.table_url(table_id, cfg.mode_from_api(table_details.get("game"))),
            colour=0x1DA3DD,
            timestamp=dt.datetime.now(dt.UTC),
        )
        embed.add_field(name="Expected MMR Changes", value=mmr_message, inline=False)
        embed.set_image(
            url=(os.getenv("WEBSITE_URL") + f"/TableImage/{table_details['id']}.png")
        )
        embed.set_footer(
            text="MKCentral Lounge",
            icon_url="https://raw.githubusercontent.com/VikeMK/Lounge-API/refs/heads/main/src/Lounge.Web/wwwroot/favicon.ico",
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(
        name="predict",
        description="Predict MMR changes for each finish position from a room post",
    )
    @app_commands.describe(
        text="Paste the room post (lines like '1. name (5831 MMR)' or "
        "'1. a, b, c (5630 MMR)')",
        seed="Your seed (defaults to the team containing your lounge name)",
    )
    async def predict(
        self,
        interaction: discord.Interaction,
        text: str,
        seed: int | None = None,
    ):
        await interaction.response.defer()

        try:
            teams = parse_room(text)
        except ValueError as e:
            await interaction.followup.send(str(e), ephemeral=True)
            return

        num_teams = len(teams)
        players_per_team = len(teams[0]["names"])
        num_players = num_teams * players_per_team

        # A room does not say its game, so use the one of the channel if it fits.
        modes = {24: "24p", 12: "12p"}
        channel_mode = resolve_mode(interaction, None)
        modes[cfg.num_players(channel_mode)] = channel_mode
        if num_players not in modes:
            expected = "- or ".join(str(size) for size in sorted(modes))
            await interaction.followup.send(
                f"Only {expected}-player rooms are supported (parsed "
                f"{num_players} players in {num_teams} teams).",
                ephemeral=True,
            )
            return

        if seed is None:
            game_mode = modes[num_players]
            player = await data_handler.fetch_player(
                str(interaction.user.id), cfg.current_season(game_mode), game_mode
            )
            if player is None or "name" not in player:
                await interaction.followup.send(
                    "Couldn't find your lounge profile from your Discord ID. "
                    "Pass `seed` manually.",
                    ephemeral=True,
                )
                return
            target = player["name"].casefold()
            matches = [
                t["seed"]
                for t in teams
                if any(n.casefold() == target for n in t["names"])
            ]
            if not matches:
                await interaction.followup.send(
                    f"Couldn't find **{player['name']}** in the room. "
                    "Pass `seed` manually.",
                    ephemeral=True,
                )
                return
            if len(matches) > 1:
                await interaction.followup.send(
                    f"Found **{player['name']}** in multiple teams "
                    f"(seeds {matches}). Pass `seed` manually.",
                    ephemeral=True,
                )
                return
            seed = matches[0]

        if not 1 <= seed <= num_teams:
            await interaction.followup.send(
                f"Seed must be between 1 and {num_teams}.", ephemeral=True
            )
            return

        try:
            deltas = predict_deltas(teams)[seed - 1]
        except ValueError as e:
            await interaction.followup.send(str(e), ephemeral=True)
            return

        team = teams[seed - 1]
        if players_per_team == 1:
            label = team["names"][0]
        else:
            label = f"Team {seed}: " + ", ".join(team["names"])

        def ord_suffix(n: int) -> str:
            if 10 <= n % 100 <= 20:
                return "th"
            return {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")

        cells = [
            f"{p}{ord_suffix(p)}: {deltas[p - 1]:+d}" for p in range(1, num_teams + 1)
        ]
        cell_w = max(len(c) for c in cells)
        # Cap at 2 columns so rows stay narrow enough for mobile Discord.
        cols = 2 if num_teams >= 8 else 1
        rows_per_col = (num_teams + cols - 1) // cols
        lines: list[str] = []
        for r in range(rows_per_col):
            parts = []
            for c in range(cols):
                idx = c * rows_per_col + r
                if idx < num_teams:
                    parts.append(cells[idx].ljust(cell_w))
            lines.append("   ".join(parts).rstrip())
        block = "```\n" + "\n".join(lines) + "\n```"

        embed = discord.Embed(
            title=f"Predicted MMR Changes for {label}",
            colour=0x1DA3DD,
            timestamp=dt.datetime.now(dt.UTC),
        )
        embed.add_field(
            name=f"Δ MMR by finish position (seed {seed}, {team['mmr']} MMR)",
            value=block,
            inline=False,
        )
        embed.set_footer(
            text="These numbers are just an estimate — your actual MMR change will be different.",
            icon_url="https://raw.githubusercontent.com/VikeMK/Lounge-API/refs/heads/main/src/Lounge.Web/wwwroot/favicon.ico",
        )
        await interaction.followup.send(embed=embed)


async def setup(bot):
    await bot.add_cog(Matches(bot))
