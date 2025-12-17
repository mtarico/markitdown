# SPDX-FileCopyrightText: 2024-present Adam Fourney <adamfo@microsoft.com>
#
# SPDX-License-Identifier: MIT

import re
from dataclasses import dataclass
from typing import Optional

from markdown_it import MarkdownIt
from mdit_py_plugins.tasklists import tasklists_plugin
from mdit_py_plugins.footnote import footnote_plugin

from .options import ConversionOptions, SanitizationOptions
from .sanitizer import Sanitizer


@dataclass(frozen=True)
class ConversionResult:
    """Result of converting Markdown to HTML."""

    html: str
    title: Optional[str] = None

    def __str__(self) -> str:
        return self.html


class MarkdownToHtml:
    """Convert Markdown text to sanitized HTML."""

    def __init__(
        self,
        *,
        conversion_options: Optional[ConversionOptions] = None,
        sanitization_options: Optional[SanitizationOptions] = None,
        sanitize: bool = True,
    ):
        """
        Initialize the converter.

        Args:
            conversion_options: Options for Markdown parsing (tables, GFM, etc.)
            sanitization_options: Options for HTML sanitization (allowed tags, attrs)
            sanitize: Whether to sanitize output HTML (default: True)
        """
        self._conversion_options = conversion_options or ConversionOptions()
        self._sanitization_options = sanitization_options or SanitizationOptions()
        self._sanitize = sanitize
        self._sanitizer = Sanitizer(self._sanitization_options) if sanitize else None
        self._md = self._create_parser()

    def _create_parser(self) -> MarkdownIt:
        """Create and configure the markdown-it-py parser."""
        # Start with common mark preset and enable GFM features manually
        md = MarkdownIt("commonmark")

        # Enable GFM features
        if self._conversion_options.tables:
            md.enable("table")

        if self._conversion_options.strikethrough:
            md.enable("strikethrough")

        # Add task lists plugin if enabled
        if self._conversion_options.task_lists:
            md.use(tasklists_plugin)

        # Add footnotes plugin if enabled
        if self._conversion_options.footnotes:
            md.use(footnote_plugin)

        return md

    def convert(self, markdown: str) -> ConversionResult:
        """
        Convert Markdown text to HTML.

        Args:
            markdown: The Markdown text to convert.

        Returns:
            ConversionResult containing the HTML output.
        """
        if not markdown:
            return ConversionResult(html="", title=None)

        # Render markdown to HTML
        html = self._md.render(markdown)

        # Extract title from first h1 if present
        title = self._extract_title(html)

        # Sanitize if enabled
        if self._sanitizer:
            html = self._sanitizer.sanitize(html)

        return ConversionResult(html=html, title=title)

    def convert_file(self, path: str) -> ConversionResult:
        """
        Convert a Markdown file to HTML.

        Args:
            path: Path to the Markdown file.

        Returns:
            ConversionResult containing the HTML output.
        """
        with open(path, "r", encoding="utf-8") as f:
            markdown = f.read()
        return self.convert(markdown)

    def _extract_title(self, html: str) -> Optional[str]:
        """Extract title from the first h1 tag in the HTML."""
        match = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.IGNORECASE | re.DOTALL)
        if match:
            # Strip any nested HTML tags from the title
            title_html = match.group(1)
            title = re.sub(r"<[^>]+>", "", title_html).strip()
            return title if title else None
        return None
