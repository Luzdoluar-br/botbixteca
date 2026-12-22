from __future__ import annotations

import re

from detectors.base import BaseDetector, BumpDetection

# Texto positivo deliberadamente conservador. Atualize apenas após validar exemplos
# reais do DISBOARD; frases de cooldown/erro nunca devem ser aceitas.
SUCCESS_PATTERNS = (
    re.compile(r"\bbump\s+(?:done|successful|successfully)\b", re.I),
    re.compile(r"\bsuccessfully\s+bumped\b", re.I),
    re.compile(r"\bserver\s+has\s+been\s+bumped\b", re.I),
    re.compile(r"\bbump\s+(?:feito|realizado|conclu[ií]do)\b", re.I),
)


class DisboardDetector(BaseDetector):
    def __init__(self, bot_id: int) -> None:
        self.bot_id = bot_id

    def detect(self, message) -> BumpDetection | None:
        if message.author.id != self.bot_id or message.guild is None:
            return None
        parts = [message.content or ""]
        for embed in message.embeds:
            parts.extend([embed.title or "", embed.description or ""])
            parts.extend(f"{field.name} {field.value}" for field in embed.fields)
        text = "\n".join(parts)
        if not any(pattern.search(text) for pattern in SUCCESS_PATTERNS):
            return None
        user_id = None
        metadata = getattr(message, "interaction_metadata", None)
        if metadata and getattr(metadata, "user", None):
            user_id = metadata.user.id
        if user_id is None and getattr(message, "interaction", None) and message.interaction.user:
            user_id = message.interaction.user.id
        return BumpDetection(user_id=user_id, service="disboard")
