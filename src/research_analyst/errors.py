"""Typed errors. Callers catch ResearchError; nothing fails silently."""
from __future__ import annotations


class ResearchError(Exception):
    """Base error with a stable machine-readable code."""

    code = "research_error"

    def __init__(self, message: str, *, code: str | None = None):
        super().__init__(message)
        if code:
            self.code = code


class ValidationError(ResearchError, ValueError):  # ValueError for v0.1 compat
    code = "validation_error"


class ConfigError(ResearchError):
    code = "config_error"


class NotFoundError(ResearchError):
    code = "not_found"


class PersistenceError(ResearchError):
    code = "persistence_error"


class VerificationError(ResearchError):
    code = "verification_error"
