import pytest
from datetime import datetime, timezone
from database.connection import Database


@pytest.mark.asyncio
async def test_guild_config_is_isolated(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    await db.connect()
    await db.initialize()
    await db.ensure_guild(100, 120)
    await db.ensure_guild(200, 120)
    await db.update_guild_config(100, interval_minutes=90, channel_id=999)
    first = await db.get_guild_config(100)
    second = await db.get_guild_config(200)
    assert first["interval_minutes"] == 90
    assert first["channel_id"] == 999
    assert second["interval_minutes"] == 120
    assert second["channel_id"] is None
    await db.close()


@pytest.mark.asyncio
async def test_duplicate_confirmation_is_ignored(tmp_path):
    db = Database(str(tmp_path / "test.db"))
    await db.connect()
    await db.initialize()
    await db.ensure_guild(100, 120)
    now = datetime.now(timezone.utc)
    first, _ = await db.register_bump(100, 555, 777, 123, now, 120)
    second, _ = await db.register_bump(100, 555, 777, 123, now, 120)
    assert first is True
    assert second is False
    await db.close()
