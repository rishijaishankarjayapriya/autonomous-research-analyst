"""Autonomous Research Analyst — verified-citation research pipeline.

Public API: ResearchService / ResearchAnalyst, Config, domain models,
verification, planner, persistence, export, benchmark.
"""
from .config import Config
from .core import ResearchAnalyst
from .errors import (ConfigError, NotFoundError, PersistenceError,
                     ResearchError, ValidationError)
from .models import Claim, Contradiction, Metrics, ResearchPlan, ResearchReport, Source
from .services import ResearchService

__version__ = "1.0.0"
__all__ = ["Config", "ResearchAnalyst", "ResearchService", "Claim", "Source",
           "ResearchPlan", "ResearchReport", "Contradiction", "Metrics",
           "ResearchError", "ValidationError", "ConfigError", "NotFoundError",
           "PersistenceError", "__version__"]
