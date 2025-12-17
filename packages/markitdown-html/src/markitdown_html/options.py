# SPDX-FileCopyrightText: 2024-present Adam Fourney <adamfo@microsoft.com>
#
# SPDX-License-Identifier: MIT

from dataclasses import dataclass, field
from typing import Optional, Set, Dict


@dataclass(frozen=True)
class ConversionOptions:
    """Options for Markdown to HTML conversion."""

    # Parser features
    tables: bool = True
    strikethrough: bool = True
    task_lists: bool = True
    footnotes: bool = False


@dataclass(frozen=True)
class SanitizationOptions:
    """Options for HTML sanitization."""

    # Allowed HTML elements (None = use default safe set)
    allowed_tags: Optional[Set[str]] = None

    # Allowed attributes per tag (None = use default safe set)
    allowed_attributes: Optional[Dict[str, Set[str]]] = None

    # URL schemes allowed in href/src attributes
    allowed_url_schemes: Set[str] = field(
        default_factory=lambda: {"http", "https", "mailto"}
    )

    # Strip HTML comments
    strip_comments: bool = True
