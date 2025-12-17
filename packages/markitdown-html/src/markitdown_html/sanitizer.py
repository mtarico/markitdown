# SPDX-FileCopyrightText: 2024-present Adam Fourney <adamfo@microsoft.com>
#
# SPDX-License-Identifier: MIT

import html
import re
from typing import Optional

import nh3

from .options import SanitizationOptions


class SanitizationError(Exception):
    """Raised when sanitization fails unexpectedly."""

    pass


# Default safe tags for Markdown-generated HTML
DEFAULT_ALLOWED_TAGS: set[str] = {
    "a",
    "abbr",
    "acronym",
    "b",
    "blockquote",
    "br",
    "code",
    "dd",
    "del",
    "div",
    "dl",
    "dt",
    "em",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "hr",
    "i",
    "img",
    "ins",
    "kbd",
    "li",
    "ol",
    "p",
    "pre",
    "q",
    "s",
    "samp",
    "span",
    "strong",
    "sub",
    "sup",
    "table",
    "tbody",
    "td",
    "tfoot",
    "th",
    "thead",
    "tr",
    "u",
    "ul",
    "input",  # for task lists
}

# Default allowed attributes per tag
# Note: For "a" tags, nh3 automatically manages the "rel" attribute
# (adds rel="noopener noreferrer"), so we don't include it here
DEFAULT_ALLOWED_ATTRIBUTES: dict[str, set[str]] = {
    "a": {"href", "title"},
    "abbr": {"title"},
    "acronym": {"title"},
    "img": {"src", "alt", "title", "width", "height"},
    "input": {"type", "checked", "disabled"},  # for task lists
    "td": {"colspan", "rowspan", "align"},
    "th": {"colspan", "rowspan", "align"},
}


# Pattern to strip all HTML tags (used in fail-closed fallback)
_STRIP_TAGS_PATTERN = re.compile(r"<[^>]*>")


class Sanitizer:
    """HTML sanitizer using nh3 with fail-closed behavior.

    This sanitizer implements a fail-closed security model:
    - If sanitization succeeds, returns the sanitized HTML
    - If sanitization fails for any reason, returns a safe fallback
      (either empty string or plain text with all HTML stripped)

    This ensures that even in the event of unexpected errors,
    potentially malicious content cannot pass through unsanitized.
    """

    def __init__(
        self,
        options: Optional[SanitizationOptions] = None,
        fail_closed_mode: str = "strip",
    ):
        """
        Initialize the sanitizer.

        Args:
            options: Sanitization options. If None, uses default safe options.
            fail_closed_mode: Behavior when sanitization fails:
                - "strip": Return input with all HTML tags stripped (default)
                - "empty": Return empty string
                - "raise": Raise SanitizationError
        """
        if fail_closed_mode not in ("strip", "empty", "raise"):
            raise ValueError(
                f"fail_closed_mode must be 'strip', 'empty', or 'raise', "
                f"got '{fail_closed_mode}'"
            )
        self._options = options or SanitizationOptions()
        self._fail_closed_mode = fail_closed_mode

    def sanitize(self, html_content: str) -> str:
        """
        Sanitize HTML to prevent XSS attacks with fail-closed behavior.

        This method implements a fail-closed security model. If sanitization
        fails for any reason (library error, unexpected input, etc.), it will
        return a safe fallback rather than potentially unsafe content.

        Args:
            html_content: The HTML string to sanitize.

        Returns:
            Sanitized HTML string. On failure, returns safe fallback based
            on fail_closed_mode setting.

        Raises:
            SanitizationError: Only if fail_closed_mode is "raise" and
                sanitization fails.
        """
        # Handle None or non-string input safely
        if html_content is None:
            return ""

        if not isinstance(html_content, str):
            return self._fail_closed_fallback(
                str(html_content),
                "Input was not a string",
            )

        # Empty input is safe
        if not html_content:
            return ""

        try:
            tags = self._options.allowed_tags or DEFAULT_ALLOWED_TAGS
            attrs = self._options.allowed_attributes or DEFAULT_ALLOWED_ATTRIBUTES

            result = nh3.clean(
                html_content,
                tags=tags,
                attributes=attrs,
                url_schemes=self._options.allowed_url_schemes,
                strip_comments=self._options.strip_comments,
            )

            # Verify the result is a string (defensive check)
            if not isinstance(result, str):
                return self._fail_closed_fallback(
                    html_content,
                    "Sanitizer returned non-string result",
                )

            # Post-sanitization verification: ensure no dangerous patterns remain
            if not self._verify_safe(result):
                return self._fail_closed_fallback(
                    html_content,
                    "Post-sanitization verification failed",
                )

            return result

        except Exception as e:
            # Any exception during sanitization triggers fail-closed behavior
            return self._fail_closed_fallback(
                html_content,
                f"Sanitization error: {type(e).__name__}: {e}",
            )

    def _fail_closed_fallback(self, original: str, reason: str) -> str:
        """
        Handle sanitization failure with fail-closed behavior.

        Args:
            original: The original input that failed sanitization.
            reason: Description of why sanitization failed.

        Returns:
            Safe fallback content.

        Raises:
            SanitizationError: If fail_closed_mode is "raise".
        """
        if self._fail_closed_mode == "raise":
            raise SanitizationError(reason)
        elif self._fail_closed_mode == "empty":
            return ""
        else:  # "strip" mode (default)
            # Strip all HTML tags and escape any remaining HTML entities
            stripped = _STRIP_TAGS_PATTERN.sub("", original)
            # Escape any remaining potentially dangerous characters
            return html.escape(stripped)

    def _verify_safe(self, sanitized: str) -> bool:
        """
        Post-sanitization verification to ensure output is safe.

        This is a defense-in-depth check that verifies the sanitized
        output doesn't contain known dangerous patterns.

        Args:
            sanitized: The sanitized HTML string.

        Returns:
            True if the output passes verification, False otherwise.
        """
        lower = sanitized.lower()

        # Check for script tags (should never appear)
        if "<script" in lower or "</script" in lower:
            return False

        # Check for javascript: URLs in href/src attributes
        if 'href="javascript:' in lower or "href='javascript:" in lower:
            return False
        if 'src="javascript:' in lower or "src='javascript:" in lower:
            return False

        # Check for event handlers (on* attributes)
        # Pattern matches: onclick=, onerror=, onload=, etc.
        if re.search(r"\bon\w+\s*=", lower):
            return False

        # Check for data: URLs in href (can be used for XSS)
        if 'href="data:' in lower or "href='data:" in lower:
            return False

        return True
