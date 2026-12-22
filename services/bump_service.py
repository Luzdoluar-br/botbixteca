from datetime import datetime, timezone

from config import settings


class BumpService:
    def __init__(self, database):
        self.db = database

    async def register_confirmed(
        self, guild_id: int, message_id: int, channel_id: int,
        user_id: int | None, confirmed_at: datetime
    ) -> bool:
        if guild_id != settings.target_guild_id or channel_id != settings.bump_channel_id:
            return False
        await self.db.ensure_guild(
            guild_id,
            settings.default_interval_minutes,
            channel_id=settings.reminder_channel_id,
            role_id=settings.reminder_role_id,
        )
        config = await self.db.get_guild_config(guild_id)
        if not config or not config["enabled"]:
            return False
        inserted, _ = await self.db.register_bump(
            guild_id=guild_id,
            message_id=message_id,
            channel_id=channel_id,
            user_id=user_id,
            confirmed_at=confirmed_at.astimezone(timezone.utc),
            interval_minutes=config["interval_minutes"],
            source="automatic",
        )
        return inserted
