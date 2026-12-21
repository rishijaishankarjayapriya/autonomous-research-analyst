"""Configuration: dataclass + RA_* environment overrides, validated eagerly."""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass

from .errors import ConfigError

logger = logging.getLogger("research_analyst")


def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(level=getattr(logging, level.upper(), logging.INFO),
                        format="%(asctime)s %(levelname)s %(name)s %(message)s")


@dataclass(frozen=True)
class Config:
    support_threshold: float = 0.6       # min token support for a claim to publish
    top_k_sources: int = 3               # sources collected per sub-question
    max_replans: int = 1                 # replanning rounds when gaps are found
    min_credibility: float = 0.0
    max_claims_per_section: int = 4  # keeps sections focused; rest stays for later sections         # drop sources below this (0 = keep, but score)
    db_path: str = ":memory:"            # SQLite path, or :memory:
    log_level: str = "INFO"

    def __post_init__(self) -> None:
        if not 0.0 <= self.support_threshold <= 1.0:
            raise ConfigError("support_threshold must be within [0, 1]")
        if not 0.0 <= self.min_credibility <= 1.0:
            raise ConfigError("min_credibility must be within [0, 1]")
        if self.top_k_sources < 1:
            raise ConfigError("top_k_sources must be >= 1")
        if self.max_replans < 0:
            raise ConfigError("max_replans must be >= 0")

    @classmethod
    def from_env(cls, prefix: str = "RA_") -> "Config":
        def get(name: str, cast, default):
            raw = os.environ.get(prefix + name)
            if raw is None:
                return default
            try:
                return cast(raw)
            except (TypeError, ValueError) as exc:
                raise ConfigError(f"invalid {prefix}{name}={raw!r}") from exc

        d = cls()
        return cls(
            support_threshold=get("SUPPORT_THRESHOLD", float, d.support_threshold),
            top_k_sources=get("TOP_K_SOURCES", int, d.top_k_sources),
            max_replans=get("MAX_REPLANS", int, d.max_replans),
            min_credibility=get("MIN_CREDIBILITY", float, d.min_credibility),
            db_path=os.environ.get(prefix + "DB_PATH", d.db_path),
            log_level=os.environ.get(prefix + "LOG_LEVEL", d.log_level),
        )
