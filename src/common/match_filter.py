"""The options that limit a command to some of a player's matches."""

from dataclasses import dataclass

from discord import app_commands

from common import data_handler
from common.formats import FORMAT_ORDER, TIER_ORDER, derive_format


class PartnerNotFound(Exception):
    pass


def filter_options(func):
    func = app_commands.describe(
        tier="Only matches of this tier",
        format="Only matches of this format",
        partner="Only matches with this player as a partner",
    )(func)
    return app_commands.choices(
        tier=[app_commands.Choice(name=t, value=t) for t in TIER_ORDER],
        format=[app_commands.Choice(name=f, value=f) for f in FORMAT_ORDER],
    )(func)


@dataclass(frozen=True)
class MatchFilter:
    game_mode: str
    tier: str | None = None
    format: str | None = None
    partner_id: int | None = None
    partner_name: str | None = None

    def __bool__(self) -> bool:
        return bool(self.tier or self.format or self.partner_id)

    @property
    def labels(self) -> list[str]:
        """Such as ["Tier A", "2v2", "with Bob"]."""
        return [
            label
            for label, used in (
                (f"Tier {self.tier}", self.tier),
                (self.format, self.format),
                (f"with {self.partner_name}", self.partner_id),
            )
            if used
        ]

    def apply(self, events: list[dict]) -> list[dict]:
        return [
            e
            for e in events
            if self.tier in (None, e.get("tier"))
            and self.format in (None, derive_format(e.get("numTeams"), self.game_mode))
            and (self.partner_id is None or self.partner_id in e.get("partnerIds", []))
        ]


async def build_filter(
    season: int,
    game_mode: str,
    tier: str | None,
    format: str | None,
    partner: str | None,
) -> MatchFilter:
    """Raises PartnerNotFound if there is no player with the given name."""
    partner_id = partner_name = None
    if partner:
        player = await data_handler.fetch_player(partner, season, game_mode)
        if player is None:
            raise PartnerNotFound(partner)
        partner_id, partner_name = player["id"], player["name"]
    return MatchFilter(game_mode, tier, format, partner_id, partner_name)
