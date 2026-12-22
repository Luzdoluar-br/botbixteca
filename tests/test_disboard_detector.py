from types import SimpleNamespace
from detectors.disboard import DisboardDetector


def message(author_id, content="", guild=True, embeds=None):
    return SimpleNamespace(
        author=SimpleNamespace(id=author_id),
        guild=object() if guild else None,
        content=content,
        embeds=embeds or [],
        interaction_metadata=None,
        interaction=None,
        reference=None,
    )


def test_accepts_official_success_message():
    detector = DisboardDetector(302050872383242240)
    assert detector.detect(message(302050872383242240, "Bump done!")) is not None


def test_rejects_non_disboard_author():
    detector = DisboardDetector(302050872383242240)
    assert detector.detect(message(123, "Bump done!")) is None


def test_rejects_cooldown_message():
    detector = DisboardDetector(302050872383242240)
    assert detector.detect(message(302050872383242240, "You can bump again in 2 hours.")) is None


def test_rejects_dm():
    detector = DisboardDetector(302050872383242240)
    assert detector.detect(message(302050872383242240, "Bump done!", guild=False)) is None


def test_accepts_portuguese_disboard_success_embed():
    detector = DisboardDetector(302050872383242240)
    embed = SimpleNamespace(title="DISBOARD: A Lista Pública de Servidores", description="Bump feito! Confira no DISBOARD.")
    assert detector.detect(message(302050872383242240, embeds=[embed])) is not None
