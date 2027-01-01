import datetime as dt
import logging

import discord
from discord import app_commands
from discord.ext import commands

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
from common.plotting import create_h2h_plot, create_partner_plot, draw
from common.stats_card import create_h2h_card


async def _build_h2h_card(
    p1: dict, p2: dict, opponent_ids: list[int], season: int, game_mode: str
) -> discord.File | None:
    """The card, or None if it could not be drawn."""
    names = f"{p1['name']} vs {p2['name']}"
    try:
        image = await create_h2h_card(p1, p2, opponent_ids, season, game_mode)
    except Exception:
        logging.exception(f"Could not draw the head-to-head card for {names}")
        return None
    description = f"S{season} {cfg.label(game_mode)} head-to-head: {names}"
    return discord.File(image, filename="h2h_card.png", description=description)


class Compare(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="h2h",
        description="Compare two players' shared matches (head-to-head)",
    )
    @app_commands.describe(
        name1="First player (lounge name, discord id, or mkc id)",
        name2="Second player (defaults to you)",
        season="Season number (default: current season)",
    )
    @style_option
    @game_mode_option
    async def h2h(
        self,
        interaction: discord.Interaction,
        name1: str,
        name2: str | None = None,
        season: int | None = None,
        game_mode: str | None = None,
        style: str = CLASSIC,
    ):
        game_mode = resolve_mode(interaction, game_mode)
        season = cfg.resolve_season(season, game_mode)
        if await reject_unsupported_season(interaction, season, game_mode):
            return
        await interaction.response.defer()

        if name2 is None:
            # caller is the implicit second player; put them on the left
            name2 = name1
            name1 = str(interaction.user.id)

        p1, p2 = await data_handler.fetch_player_infos(
            [name1, name2], season, game_mode
        )
        if p1 is None:
            await interaction.followup.send(
                f"Player '{name1}' not found.", ephemeral=True
            )
            return
        if p2 is None:
            await interaction.followup.send(
                f"Player '{name2}' not found.", ephemeral=True
            )
            return

        if p1.get("playerId") == p2.get("playerId"):
            await interaction.followup.send(
                "You can't compare a player to themselves.", ephemeral=True
            )
            return

        c1 = {
            e["changeId"]: e
            for e in data_handler.get_table_events(p1)
            if "changeId" in e
        }
        c2 = {
            e["changeId"]: e
            for e in data_handler.get_table_events(p2)
            if "changeId" in e
        }
        shared_ids = sorted(
            set(c1) & set(c2), key=lambda k: c1[k]["time"], reverse=True
        )

        if not shared_ids:
            await interaction.followup.send(
                f"No shared {game_mode} matches found between "
                f"{p1['name']} and {p2['name']}.",
                ephemeral=True,
            )
            return

        pid1, pid2 = p1["playerId"], p2["playerId"]
        opponent_ids = []
        for cid in shared_ids:
            partners1 = c1[cid].get("partnerIds") or []
            partners2 = c2[cid].get("partnerIds") or []
            if pid2 not in partners1 and pid1 not in partners2:
                opponent_ids.append(cid)

        if not opponent_ids:
            await interaction.followup.send(
                f"{p1['name']} and {p2['name']} have only played {game_mode} "
                "matches as teammates — no head-to-head matches to compare.",
                ephemeral=True,
            )
            return

        if style == CARD:
            file = await _build_h2h_card(p1, p2, opponent_ids, season, game_mode)
            if file:
                await interaction.followup.send(file=file)
                return

        p1_beats_p2 = sum(
            1 for cid in opponent_ids if c1[cid]["rank"] < c2[cid]["rank"]
        )
        p2_beats_p1 = sum(
            1 for cid in opponent_ids if c2[cid]["rank"] < c1[cid]["rank"]
        )
        ties = len(opponent_ids) - p1_beats_p2 - p2_beats_p1

        n = len(opponent_ids)
        scores1 = [c1[cid].get("score", 0) for cid in opponent_ids]
        scores2 = [c2[cid].get("score", 0) for cid in opponent_ids]
        ranks1 = [c1[cid].get("rank", 0) for cid in opponent_ids]
        ranks2 = [c2[cid].get("rank", 0) for cid in opponent_ids]
        p1_avg = sum(scores1) / n
        p2_avg = sum(scores2) / n
        p1_avg_rank = sum(ranks1) / n
        p2_avg_rank = sum(ranks2) / n
        p1_outscored = sum(1 for a, b in zip(scores1, scores2) if a > b)
        p2_outscored = sum(1 for a, b in zip(scores1, scores2) if b > a)

        p1_total_delta = sum(c1[cid].get("mmrDelta", 0) for cid in opponent_ids)
        p2_total_delta = sum(c2[cid].get("mmrDelta", 0) for cid in opponent_ids)

        def _biggest_win(my, other):
            best_cid = None
            best_margin = 0
            for cid in opponent_ids:
                margin = my[cid].get("score", 0) - other[cid].get("score", 0)
                if margin > best_margin:
                    best_margin = margin
                    best_cid = cid
            if best_cid is None:
                return None
            return {
                "date": my[best_cid]["time"][:10],
                "tier": my[best_cid].get("tier", "?"),
                "table_id": best_cid,
                "my_score": my[best_cid].get("score", 0),
                "other_score": other[best_cid].get("score", 0),
                "diff": best_margin,
            }

        p1_biggest_win = _biggest_win(c1, c2)
        p2_biggest_win = _biggest_win(c2, c1)

        recent = []
        for cid in opponent_ids[:10]:
            r1, r2 = c1[cid], c2[cid]
            recent.append(
                {
                    "date": r1["time"][:10],
                    "tier": r1.get("tier", "?"),
                    "p1_score": r1.get("score", 0),
                    "p1_delta": r1.get("mmrDelta", 0),
                    "p2_score": r2.get("score", 0),
                    "p2_delta": r2.get("mmrDelta", 0),
                    "p1_rank": r1.get("rank", "?"),
                    "p2_rank": r2.get("rank", "?"),
                }
            )

        stats = {
            "p1_name": p1["name"],
            "p2_name": p2["name"],
            "p1_country": p1.get("countryCode", ""),
            "p2_country": p2.get("countryCode", ""),
            "p1_mmr": p1.get("mmr"),
            "p2_mmr": p2.get("mmr"),
            "shared": n,
            "p1_beats_p2": p1_beats_p2,
            "p2_beats_p1": p2_beats_p1,
            "ties": ties,
            "p1_avg_score": p1_avg,
            "p2_avg_score": p2_avg,
            "p1_avg_rank": p1_avg_rank,
            "p2_avg_rank": p2_avg_rank,
            "p1_outscored": p1_outscored,
            "p2_outscored": p2_outscored,
            "p1_mmr_delta": p1_total_delta,
            "p2_mmr_delta": p2_total_delta,
            "p1_biggest_win": p1_biggest_win,
            "p2_biggest_win": p2_biggest_win,
            "recent": recent,
        }

        plot_image = await draw(
            create_h2h_plot, stats=stats, season=season, game_mode=game_mode
        )
        file = discord.File(plot_image, filename="h2h.png")

        embed = discord.Embed(
            title=f"S{season} Head-to-Head - {cfg.label(game_mode)}",
            description=f"### {p1['name']} vs {p2['name']}",
            colour=0x1DA3DD,
            timestamp=dt.datetime.now(dt.UTC),
        )
        embed.set_image(url="attachment://h2h.png")
        embed.set_footer(
            text="MKCentral Lounge",
            icon_url="https://raw.githubusercontent.com/VikeMK/Lounge-API/refs/heads/main/src/Lounge.Web/wwwroot/favicon.ico",
        )
        await interaction.followup.send(embed=embed, file=file)

    @app_commands.command(
        name="partner",
        description="Compare two players' shared matches as partners",
    )
    @app_commands.describe(
        name1="First player (lounge name, discord id, or mkc id)",
        name2="Second player (defaults to you)",
        season="Season number (default: current season)",
    )
    @game_mode_option
    async def partner(
        self,
        interaction: discord.Interaction,
        name1: str,
        name2: str | None = None,
        season: int | None = None,
        game_mode: str | None = None,
    ):
        game_mode = resolve_mode(interaction, game_mode)
        season = cfg.resolve_season(season, game_mode)
        if await reject_unsupported_season(interaction, season, game_mode):
            return
        await interaction.response.defer()

        if name2 is None:
            name2 = name1
            name1 = str(interaction.user.id)

        p1, p2 = await data_handler.fetch_player_infos(
            [name1, name2], season, game_mode
        )
        if p1 is None:
            await interaction.followup.send(
                f"Player '{name1}' not found.", ephemeral=True
            )
            return
        if p2 is None:
            await interaction.followup.send(
                f"Player '{name2}' not found.", ephemeral=True
            )
            return

        if p1.get("playerId") == p2.get("playerId"):
            await interaction.followup.send(
                "You can't compare a player to themselves.", ephemeral=True
            )
            return

        c1 = {
            e["changeId"]: e
            for e in data_handler.get_table_events(p1)
            if "changeId" in e
        }
        c2 = {
            e["changeId"]: e
            for e in data_handler.get_table_events(p2)
            if "changeId" in e
        }
        shared = set(c1) & set(c2)

        pid1, pid2 = p1["playerId"], p2["playerId"]
        partner_ids = sorted(
            [
                cid
                for cid in shared
                if pid2 in (c1[cid].get("partnerIds") or [])
                or pid1 in (c2[cid].get("partnerIds") or [])
            ],
            key=lambda k: c1[k]["time"],
            reverse=True,
        )

        if not partner_ids:
            await interaction.followup.send(
                f"{p1['name']} and {p2['name']} have not played as partners "
                f"in {cfg.short_label(game_mode)} S{season}.",
                ephemeral=True,
            )
            return

        n = len(partner_ids)
        deltas = [c1[cid].get("mmrDelta", 0) for cid in partner_ids]
        wins = sum(1 for d in deltas if d > 0)
        losses = sum(1 for d in deltas if d < 0)
        total_delta = sum(deltas)

        scores1 = [c1[cid].get("score", 0) for cid in partner_ids]
        scores2 = [c2[cid].get("score", 0) for cid in partner_ids]
        ranks = [c1[cid].get("rank", 0) for cid in partner_ids]

        p1_avg = sum(scores1) / n
        p2_avg = sum(scores2) / n
        avg_rank = sum(ranks) / n
        win_rate = wins / n
        p1_best = max(scores1)
        p2_best = max(scores2)

        def _best_performance(scorer_changes, other_changes):
            best_cid = max(partner_ids, key=lambda k: scorer_changes[k].get("score", 0))
            e_self = scorer_changes[best_cid]
            e_other = other_changes[best_cid]
            return {
                "date": e_self["time"][:10],
                "tier": e_self.get("tier", "?"),
                "table_id": best_cid,
                "self_score": e_self.get("score", 0),
                "other_score": e_other.get("score", 0),
                "rank": e_self.get("rank", 0),
                "num_teams": e_self.get("numTeams", 0),
                "delta": e_self.get("mmrDelta", 0),
            }

        p1_best_match = _best_performance(c1, c2)
        p2_best_match = _best_performance(c2, c1)

        recent = []
        for cid in partner_ids[:10]:
            e1 = c1[cid]
            e2 = c2[cid]
            recent.append(
                {
                    "date": e1["time"][:10],
                    "tier": e1.get("tier", "?"),
                    "p1_score": e1.get("score", 0),
                    "p2_score": e2.get("score", 0),
                    "rank": e1.get("rank", 0),
                    "num_teams": e1.get("numTeams", 0),
                    "delta": e1.get("mmrDelta", 0),
                }
            )

        stats = {
            "p1_name": p1["name"],
            "p2_name": p2["name"],
            "p1_country": p1.get("countryCode", ""),
            "p2_country": p2.get("countryCode", ""),
            "p1_mmr": p1.get("mmr"),
            "p2_mmr": p2.get("mmr"),
            "shared": n,
            "wins": wins,
            "losses": losses,
            "total_delta": total_delta,
            "p1_avg_score": p1_avg,
            "p2_avg_score": p2_avg,
            "p1_best_score": p1_best,
            "p2_best_score": p2_best,
            # avg_rank is computed and exposed for future use but not
            # currently rendered in the partner plot.
            "avg_rank": avg_rank,
            "win_rate": win_rate,
            "p1_best_match": p1_best_match,
            "p2_best_match": p2_best_match,
            "recent": recent,
        }

        plot_image = await draw(
            create_partner_plot, stats=stats, season=season, game_mode=game_mode
        )
        file = discord.File(plot_image, filename="partner.png")

        embed = discord.Embed(
            title=f"S{season} Partner - {cfg.label(game_mode)}",
            description=f"### {p1['name']} & {p2['name']}",
            colour=0x1DA3DD,
            timestamp=dt.datetime.now(dt.UTC),
        )
        embed.set_image(url="attachment://partner.png")
        embed.set_footer(
            text="MKCentral Lounge",
            icon_url="https://raw.githubusercontent.com/VikeMK/Lounge-API/refs/heads/main/src/Lounge.Web/wwwroot/favicon.ico",
        )
        await interaction.followup.send(embed=embed, file=file)


async def setup(bot):
    await bot.add_cog(Compare(bot))
