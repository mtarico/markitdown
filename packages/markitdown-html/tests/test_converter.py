# SPDX-FileCopyrightText: 2024-present Adam Fourney <adamfo@microsoft.com>
#
# SPDX-License-Identifier: MIT

import tempfile
import os
import pytest

from markitdown_html import MarkdownToHtml, ConversionOptions, ConversionResult


class TestBasicConversion:
    """Test basic Markdown to HTML conversion."""

    def test_heading_h1(self):
        converter = MarkdownToHtml()
        result = converter.convert("# Hello World")
        assert "<h1>" in result.html
        assert "Hello World" in result.html
        assert "</h1>" in result.html

    def test_heading_h2(self):
        converter = MarkdownToHtml()
        result = converter.convert("## Second Level")
        assert "<h2>" in result.html
        assert "Second Level" in result.html

    def test_heading_h3(self):
        converter = MarkdownToHtml()
        result = converter.convert("### Third Level")
        assert "<h3>" in result.html
        assert "Third Level" in result.html

    def test_paragraph(self):
        converter = MarkdownToHtml()
        result = converter.convert("This is a paragraph.")
        assert "<p>" in result.html
        assert "This is a paragraph." in result.html
        assert "</p>" in result.html

    def test_bold(self):
        converter = MarkdownToHtml()
        result = converter.convert("This is **bold** text.")
        assert "<strong>" in result.html
        assert "bold" in result.html
        assert "</strong>" in result.html

    def test_italic(self):
        converter = MarkdownToHtml()
        result = converter.convert("This is *italic* text.")
        assert "<em>" in result.html
        assert "italic" in result.html
        assert "</em>" in result.html

    def test_bold_and_italic(self):
        converter = MarkdownToHtml()
        result = converter.convert("This is ***bold and italic*** text.")
        assert "<strong>" in result.html
        assert "<em>" in result.html

    def test_link(self):
        converter = MarkdownToHtml()
        result = converter.convert("[Example](https://example.com)")
        assert 'href="https://example.com"' in result.html
        assert ">Example</a>" in result.html

    def test_link_with_title(self):
        converter = MarkdownToHtml()
        result = converter.convert('[Example](https://example.com "Example Site")')
        assert 'href="https://example.com"' in result.html
        assert 'title="Example Site"' in result.html

    def test_image(self):
        converter = MarkdownToHtml()
        result = converter.convert("![Alt text](https://example.com/image.png)")
        assert "<img" in result.html
        assert 'src="https://example.com/image.png"' in result.html
        assert 'alt="Alt text"' in result.html

    def test_inline_code(self):
        converter = MarkdownToHtml()
        result = converter.convert("Use `code` here.")
        assert "<code>" in result.html
        assert "code" in result.html
        assert "</code>" in result.html

    def test_code_block(self):
        converter = MarkdownToHtml()
        result = converter.convert("```python\nprint('hello')\n```")
        assert "<pre>" in result.html
        assert "<code>" in result.html
        assert "print" in result.html

    def test_blockquote(self):
        converter = MarkdownToHtml()
        result = converter.convert("> This is a quote.")
        assert "<blockquote>" in result.html
        assert "This is a quote." in result.html

    def test_unordered_list(self):
        converter = MarkdownToHtml()
        result = converter.convert("- Item 1\n- Item 2\n- Item 3")
        assert "<ul>" in result.html
        assert "<li>" in result.html
        assert "Item 1" in result.html
        assert "Item 2" in result.html
        assert "Item 3" in result.html

    def test_ordered_list(self):
        converter = MarkdownToHtml()
        result = converter.convert("1. First\n2. Second\n3. Third")
        assert "<ol>" in result.html
        assert "<li>" in result.html
        assert "First" in result.html
        assert "Second" in result.html

    def test_horizontal_rule(self):
        converter = MarkdownToHtml()
        result = converter.convert("---")
        assert "<hr" in result.html

    def test_empty_input(self):
        converter = MarkdownToHtml()
        result = converter.convert("")
        assert result.html == ""
        assert result.title is None

    def test_whitespace_only(self):
        converter = MarkdownToHtml()
        result = converter.convert("   \n\n   ")
        # Whitespace-only input should produce minimal output
        assert "<script>" not in result.html

    def test_unicode(self):
        converter = MarkdownToHtml()
        result = converter.convert("# Héllo Wörld 你好 🎉")
        assert "Héllo" in result.html
        assert "Wörld" in result.html
        assert "你好" in result.html
        assert "🎉" in result.html


class TestTitleExtraction:
    """Test title extraction from h1 tags."""

    def test_title_from_h1(self):
        converter = MarkdownToHtml()
        result = converter.convert("# My Title\n\nSome content.")
        assert result.title == "My Title"

    def test_title_with_formatting(self):
        converter = MarkdownToHtml()
        result = converter.convert("# My **Bold** Title\n\nContent.")
        assert result.title == "My Bold Title"

    def test_no_h1_no_title(self):
        converter = MarkdownToHtml()
        result = converter.convert("## Not H1\n\nContent.")
        assert result.title is None

    def test_empty_h1(self):
        converter = MarkdownToHtml()
        result = converter.convert("# \n\nContent.")
        assert result.title is None


class TestConversionResult:
    """Test ConversionResult class."""

    def test_str_returns_html(self):
        result = ConversionResult(html="<p>Hello</p>", title="Test")
        assert str(result) == "<p>Hello</p>"

    def test_frozen_dataclass(self):
        result = ConversionResult(html="<p>Hello</p>", title="Test")
        with pytest.raises(Exception):  # FrozenInstanceError
            result.html = "new value"


class TestTableConversion:
    """Test table conversion."""

    def test_basic_table(self):
        converter = MarkdownToHtml(
            conversion_options=ConversionOptions(tables=True)
        )
        md = """
| Header 1 | Header 2 |
|----------|----------|
| Cell 1   | Cell 2   |
"""
        result = converter.convert(md)
        assert "<table>" in result.html
        assert "<th>" in result.html
        assert "<td>" in result.html
        assert "Header 1" in result.html
        assert "Cell 1" in result.html

    def test_tables_disabled(self):
        converter = MarkdownToHtml(
            conversion_options=ConversionOptions(tables=False)
        )
        md = """
| Header 1 | Header 2 |
|----------|----------|
| Cell 1   | Cell 2   |
"""
        result = converter.convert(md)
        # Table should not be parsed as a table when disabled
        assert "<table>" not in result.html


class TestStrikethrough:
    """Test strikethrough conversion."""

    def test_strikethrough_enabled(self):
        converter = MarkdownToHtml(
            conversion_options=ConversionOptions(strikethrough=True)
        )
        result = converter.convert("This is ~~deleted~~ text.")
        assert "<del>" in result.html or "<s>" in result.html
        assert "deleted" in result.html

    def test_strikethrough_disabled(self):
        converter = MarkdownToHtml(
            conversion_options=ConversionOptions(strikethrough=False)
        )
        result = converter.convert("This is ~~not deleted~~ text.")
        # Strikethrough should not be converted
        assert "<del>" not in result.html
        assert "<s>" not in result.html
        assert "~~" in result.html


class TestTaskLists:
    """Test task list conversion."""

    def test_task_list_checked(self):
        converter = MarkdownToHtml(
            conversion_options=ConversionOptions(task_lists=True)
        )
        result = converter.convert("- [x] Completed task")
        assert "<input" in result.html
        assert "checked" in result.html

    def test_task_list_unchecked(self):
        converter = MarkdownToHtml(
            conversion_options=ConversionOptions(task_lists=True)
        )
        result = converter.convert("- [ ] Pending task")
        assert "<input" in result.html
        # Should not have checked attribute
        assert 'checked=""' not in result.html or "checked" not in result.html.replace(
            'type="checkbox"', ""
        )


class TestFileConversion:
    """Test file conversion."""

    def test_convert_file(self):
        converter = MarkdownToHtml()

        # Create a temporary markdown file
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".md", delete=False, encoding="utf-8"
        ) as f:
            f.write("# Test File\n\nThis is content from a file.")
            temp_path = f.name

        try:
            result = converter.convert_file(temp_path)
            assert "<h1>" in result.html
            assert "Test File" in result.html
            assert result.title == "Test File"
        finally:
            os.unlink(temp_path)


class TestSanitizationToggle:
    """Test sanitization enable/disable."""

    def test_sanitization_enabled_by_default(self):
        converter = MarkdownToHtml()
        # Script in raw HTML should be sanitized
        result = converter.convert("<script>alert('xss')</script><p>Hello</p>")
        assert "<script>" not in result.html
        assert "Hello" in result.html

    def test_sanitization_disabled(self):
        converter = MarkdownToHtml(sanitize=False)
        # With sanitization disabled, HTML passes through (but markdown-it may escape it)
        result = converter.convert("<p>Raw HTML</p>")
        assert "Raw HTML" in result.html


class TestConversionOptions:
    """Test various conversion option combinations."""

    def test_all_options_enabled(self):
        converter = MarkdownToHtml(
            conversion_options=ConversionOptions(
                tables=True,
                strikethrough=True,
                task_lists=True,
                footnotes=True,
            )
        )
        result = converter.convert("# Test\n\nSome text")
        assert "<h1>" in result.html

    def test_all_options_disabled(self):
        converter = MarkdownToHtml(
            conversion_options=ConversionOptions(
                tables=False,
                strikethrough=False,
                task_lists=False,
                footnotes=False,
            )
        )
        result = converter.convert("# Test\n\n~~strikethrough~~")
        assert "<h1>" in result.html
        assert "<del>" not in result.html
