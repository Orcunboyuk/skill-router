"""Zero-dependency lazy-loading skill router for AI coding agents."""

from .router import SkillEntry, discover_skills, expand_terms, search_skills

__all__ = ["SkillEntry", "discover_skills", "expand_terms", "search_skills"]
__version__ = "0.1.0"
