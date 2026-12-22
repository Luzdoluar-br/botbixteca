from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class BumpDetection:
    user_id: int | None
    service: str


class BaseDetector:
    def detect(self, message: Any) -> BumpDetection | None:
        raise NotImplementedError
