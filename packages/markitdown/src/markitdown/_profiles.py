# SPDX-FileCopyrightText: 2024-present Adam Fourney <adamfo@microsoft.com>
#
# SPDX-License-Identifier: MIT
"""
Conversion profiles for MarkItDown.

Profiles are preset configurations that optimize conversion for specific use cases.
They map to existing MarkItDown options and do not introduce new functionality,
just sensible defaults for common scenarios.

Usage:
    from markitdown import MarkItDown, PROFILES, ConversionProfile

    # Use a built-in profile
    md = MarkItDown(profile="llm")

    # Or reference by name
    md = MarkItDown(profile=PROFILES["llm"])

    # Profiles can be combined with other options (options override profile defaults)
    md = MarkItDown(profile="llm", keep_data_uris=True)
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union


@dataclass(frozen=True)
class ConversionProfile:
    """
    A conversion profile defines preset options for MarkItDown.

    Attributes:
        name: Identifier for the profile (e.g., "llm", "plain", "fast")
        description: Human-readable description of the profile's purpose
        converter_options: Default kwargs passed to converters during conversion
        disabled_converters: List of converter class names to skip (optional)
        priority_overrides: Dict mapping converter class names to priority values (optional)
        enable_plugins: Default plugin enablement (None = use caller's setting, True/False = override)
    """

    name: str
    description: str
    converter_options: Dict[str, Any] = field(default_factory=dict)
    disabled_converters: List[str] = field(default_factory=list)
    priority_overrides: Dict[str, float] = field(default_factory=dict)
    enable_plugins: Optional[bool] = None

    def get_options(self) -> Dict[str, Any]:
        """Return a copy of the converter options."""
        return dict(self.converter_options)


# Built-in profiles
# -----------------

# Default profile: standard behavior, no special optimizations
DEFAULT_PROFILE = ConversionProfile(
    name="default",
    description="Standard conversion with default settings",
    converter_options={},
)

# LLM profile: optimized for feeding content to language models
# - Strips data URIs (base64 images) to reduce token count
# - Keeps structure intact for context understanding
LLM_PROFILE = ConversionProfile(
    name="llm",
    description="Optimized for LLM consumption: strips data URIs, preserves structure",
    converter_options={
        "keep_data_uris": False,
    },
)

# Fast profile: prioritizes speed over completeness
# - Strips data URIs
# - Disables converters that require external dependencies or are slow
# - Disables plugins by default (can be overridden with explicit enable_plugins=True)
FAST_PROFILE = ConversionProfile(
    name="fast",
    description="Prioritizes speed: disables slow converters and external dependencies",
    converter_options={
        "keep_data_uris": False,
    },
    disabled_converters=[
        "DocumentIntelligenceConverter",  # Requires external API calls
        "YouTubeConverter",  # Requires network requests
        "WikipediaConverter",  # Requires network requests
        "BingSerpConverter",  # Requires network requests
    ],
    enable_plugins=False,
)

# Plain profile: maximum text extraction, minimal formatting
# - Strips data URIs
# - Best for scenarios where you just need the text content
PLAIN_PROFILE = ConversionProfile(
    name="plain",
    description="Maximum text extraction with minimal markdown formatting",
    converter_options={
        "keep_data_uris": False,
    },
)

# Rich profile: preserves as much content as possible
# - Keeps data URIs (embedded images)
# - Enables plugins by default for maximum content extraction
# - Good for archival or when output will be rendered
RICH_PROFILE = ConversionProfile(
    name="rich",
    description="Preserves maximum content including embedded images and plugins",
    converter_options={
        "keep_data_uris": True,
    },
    enable_plugins=True,
)


# Profile registry
PROFILES: Dict[str, ConversionProfile] = {
    "default": DEFAULT_PROFILE,
    "llm": LLM_PROFILE,
    "fast": FAST_PROFILE,
    "plain": PLAIN_PROFILE,
    "rich": RICH_PROFILE,
}


def get_profile(profile: Union[str, ConversionProfile, None]) -> Optional[ConversionProfile]:
    """
    Resolve a profile from a string name or return the profile if already a ConversionProfile.

    Args:
        profile: Profile name (str), ConversionProfile instance, or None

    Returns:
        ConversionProfile instance or None

    Raises:
        ValueError: If profile name is not found in PROFILES registry
    """
    if profile is None:
        return None
    if isinstance(profile, ConversionProfile):
        return profile
    if isinstance(profile, str):
        if profile not in PROFILES:
            available = ", ".join(sorted(PROFILES.keys()))
            raise ValueError(
                f"Unknown profile: '{profile}'. Available profiles: {available}"
            )
        return PROFILES[profile]
    raise TypeError(
        f"profile must be a string, ConversionProfile, or None, got {type(profile).__name__}"
    )


def list_profiles() -> List[str]:
    """Return a list of available profile names."""
    return list(PROFILES.keys())
