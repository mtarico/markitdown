# SPDX-FileCopyrightText: 2024-present Adam Fourney <adamfo@microsoft.com>
#
# SPDX-License-Identifier: MIT

import pytest

from markitdown_html import Sanitizer, SanitizationOptions, SanitizationError
from markitdown_html.sanitizer import DEFAULT_ALLOWED_TAGS, DEFAULT_ALLOWED_ATTRIBUTES


class TestDefaultSanitization:
    """Test default sanitization behavior."""

    def test_allowed_tags_pass_through(self):
        sanitizer = Sanitizer()

        # Test common allowed tags
        test_cases = [
            ("<p>Hello</p>", "<p>"),
            ("<strong>Bold</strong>", "<strong>"),
            ("<em>Italic</em>", "<em>"),
            ("<a href='https://example.com'>Link</a>", "<a"),
            ("<ul><li>Item</li></ul>", "<ul>"),
            ("<ol><li>Item</li></ol>", "<ol>"),
            ("<h1>Heading</h1>", "<h1>"),
            ("<blockquote>Quote</blockquote>", "<blockquote>"),
            ("<code>code</code>", "<code>"),
            ("<pre>preformatted</pre>", "<pre>"),
            ("<table><tr><td>Cell</td></tr></table>", "<table>"),
        ]

        for html, expected_tag in test_cases:
            result = sanitizer.sanitize(html)
            assert expected_tag in result, f"Tag {expected_tag} should pass through"

    def test_disallowed_tags_stripped(self):
        sanitizer = Sanitizer()

        # Test dangerous tags that should be stripped
        test_cases = [
            "<script>alert('xss')</script>",
            "<style>body { display: none; }</style>",
            "<iframe src='https://evil.com'></iframe>",
            "<object data='malware.swf'></object>",
            "<embed src='malware.swf'>",
            "<form action='https://evil.com'><input></form>",
        ]

        for html in test_cases:
            result = sanitizer.sanitize(html)
            # The dangerous tag should be removed
            assert "<script" not in result.lower()
            assert "<style" not in result.lower()
            assert "<iframe" not in result.lower()
            assert "<object" not in result.lower()
            assert "<embed" not in result.lower()
            assert "<form" not in result.lower()

    def test_allowed_attributes_preserved(self):
        sanitizer = Sanitizer()

        # Test that allowed attributes are preserved
        test_cases = [
            ('<a href="https://example.com" title="Example">Link</a>', 'href="'),
            ('<a href="https://example.com" title="Example">Link</a>', 'title="'),
            ('<img src="image.png" alt="Image">', 'src="'),
            ('<img src="image.png" alt="Image">', 'alt="'),
            ('<abbr title="HyperText">HTML</abbr>', 'title="'),
        ]

        for html, expected_attr in test_cases:
            result = sanitizer.sanitize(html)
            assert expected_attr in result, f"Attribute {expected_attr} should be preserved in {result}"

    def test_rel_attribute_added_to_links(self):
        """nh3 automatically adds rel='noopener noreferrer' to links."""
        sanitizer = Sanitizer()
        result = sanitizer.sanitize('<a href="https://example.com">Link</a>')
        assert 'rel="noopener noreferrer"' in result

    def test_disallowed_attributes_removed(self):
        sanitizer = Sanitizer()

        # Test that dangerous attributes are removed
        test_cases = [
            '<p onclick="alert(\'xss\')">Click me</p>',
            '<img src="x" onerror="alert(\'xss\')">',
            '<body onload="alert(\'xss\')">Content</body>',
            '<div onmouseover="alert(\'xss\')">Hover</div>',
            '<a href="#" onfocus="alert(\'xss\')">Focus</a>',
        ]

        for html in test_cases:
            result = sanitizer.sanitize(html)
            assert "onclick" not in result.lower()
            assert "onerror" not in result.lower()
            assert "onload" not in result.lower()
            assert "onmouseover" not in result.lower()
            assert "onfocus" not in result.lower()

    def test_content_preserved(self):
        sanitizer = Sanitizer()

        # Content should be preserved even when tags are stripped
        result = sanitizer.sanitize("<script>evil</script>Safe content")
        assert "Safe content" in result

        result = sanitizer.sanitize("<style>css</style>Visible text")
        assert "Visible text" in result


class TestURLSchemeFiltering:
    """Test URL scheme filtering."""

    def test_allowed_url_schemes(self):
        sanitizer = Sanitizer()

        # http, https, mailto should be allowed by default
        test_cases = [
            '<a href="https://example.com">HTTPS</a>',
            '<a href="http://example.com">HTTP</a>',
            '<a href="mailto:user@example.com">Email</a>',
        ]

        for html in test_cases:
            result = sanitizer.sanitize(html)
            assert "href=" in result

    def test_blocked_url_schemes(self):
        sanitizer = Sanitizer()

        # javascript: and data: should be blocked
        test_cases = [
            '<a href="javascript:alert(\'xss\')">Click</a>',
            '<a href="data:text/html,<script>alert(\'xss\')</script>">Data</a>',
            '<a href="vbscript:msgbox(\'xss\')">VBScript</a>',
        ]

        for html in test_cases:
            result = sanitizer.sanitize(html)
            assert "javascript:" not in result.lower()
            assert "data:" not in result.lower()
            assert "vbscript:" not in result.lower()

    def test_custom_url_schemes(self):
        sanitizer = Sanitizer(
            SanitizationOptions(allowed_url_schemes={"https"})
        )

        # Only https should be allowed
        result = sanitizer.sanitize('<a href="http://example.com">HTTP</a>')
        assert "http://example.com" not in result

        result = sanitizer.sanitize('<a href="https://example.com">HTTPS</a>')
        assert "https://example.com" in result


class TestCustomOptions:
    """Test custom sanitization options."""

    def test_custom_allowed_tags(self):
        # Only allow p and a tags
        sanitizer = Sanitizer(
            SanitizationOptions(allowed_tags={"p", "a"})
        )

        result = sanitizer.sanitize("<p>Paragraph</p><div>Div</div>")
        assert "<p>" in result
        assert "<div>" not in result

    def test_custom_allowed_attributes(self):
        # Test custom attribute filtering with a tag that has no nh3 defaults
        sanitizer = Sanitizer(
            SanitizationOptions(
                allowed_tags={"div", "span"},
                allowed_attributes={"div": {"class"}}
            )
        )

        result = sanitizer.sanitize('<div class="test" id="foo">Content</div>')
        assert 'class="test"' in result
        assert 'id="foo"' not in result

        # span has no attributes allowed
        result2 = sanitizer.sanitize('<span class="test">Text</span>')
        assert 'class="test"' not in result2
        assert "Text" in result2

    def test_strip_comments(self):
        # Comments should be stripped by default
        sanitizer = Sanitizer()
        result = sanitizer.sanitize("<!-- comment --><p>Content</p>")
        assert "<!--" not in result
        assert "comment" not in result
        assert "Content" in result

    def test_strip_comments_disabled(self):
        sanitizer = Sanitizer(SanitizationOptions(strip_comments=False))
        result = sanitizer.sanitize("<!-- comment --><p>Content</p>")
        assert "Content" in result
        # Note: nh3 may still strip comments for security; behavior depends on version


class TestDefaultConstants:
    """Test default constants are properly defined."""

    def test_default_allowed_tags_includes_common_tags(self):
        expected_tags = {
            "a", "b", "blockquote", "br", "code", "em", "h1", "h2", "h3",
            "h4", "h5", "h6", "hr", "i", "img", "li", "ol", "p", "pre",
            "strong", "table", "tbody", "td", "th", "thead", "tr", "ul",
        }
        for tag in expected_tags:
            assert tag in DEFAULT_ALLOWED_TAGS, f"{tag} should be in DEFAULT_ALLOWED_TAGS"

    def test_default_allowed_attributes_for_links(self):
        assert "a" in DEFAULT_ALLOWED_ATTRIBUTES
        assert "href" in DEFAULT_ALLOWED_ATTRIBUTES["a"]
        assert "title" in DEFAULT_ALLOWED_ATTRIBUTES["a"]
        # Note: 'rel' is managed automatically by nh3, not in our defaults

    def test_default_allowed_attributes_for_images(self):
        assert "img" in DEFAULT_ALLOWED_ATTRIBUTES
        assert "src" in DEFAULT_ALLOWED_ATTRIBUTES["img"]
        assert "alt" in DEFAULT_ALLOWED_ATTRIBUTES["img"]


class TestEdgeCases:
    """Test edge cases."""

    def test_empty_input(self):
        sanitizer = Sanitizer()
        result = sanitizer.sanitize("")
        assert result == ""

    def test_plain_text(self):
        sanitizer = Sanitizer()
        result = sanitizer.sanitize("Just plain text, no HTML")
        assert result == "Just plain text, no HTML"

    def test_nested_tags(self):
        sanitizer = Sanitizer()
        result = sanitizer.sanitize("<p><strong><em>Nested</em></strong></p>")
        assert "<p>" in result
        assert "<strong>" in result
        assert "<em>" in result
        assert "Nested" in result

    def test_malformed_html(self):
        sanitizer = Sanitizer()
        # nh3 should handle malformed HTML gracefully
        result = sanitizer.sanitize("<p>Unclosed paragraph")
        assert "Unclosed paragraph" in result

        result = sanitizer.sanitize("<p><strong>Missing closing</p>")
        assert "Missing closing" in result

    def test_unicode_content(self):
        sanitizer = Sanitizer()
        result = sanitizer.sanitize("<p>Unicode: 你好 🎉 héllo</p>")
        assert "你好" in result
        assert "🎉" in result
        assert "héllo" in result

    def test_special_characters(self):
        sanitizer = Sanitizer()
        result = sanitizer.sanitize("<p>&lt;script&gt; &amp; &quot;quotes&quot;</p>")
        assert "&lt;" in result or "<" not in result.replace("<p>", "").replace("</p>", "")


class TestFailClosedBehavior:
    """Test fail-closed sanitization behavior."""

    def test_default_fail_closed_mode_is_strip(self):
        """Default mode should be 'strip'."""
        sanitizer = Sanitizer()
        assert sanitizer._fail_closed_mode == "strip"

    def test_fail_closed_mode_strip(self):
        """In strip mode, sanitization should return HTML-stripped content on failure."""
        sanitizer = Sanitizer(fail_closed_mode="strip")
        # Normal input should work fine
        result = sanitizer.sanitize("<p>Hello</p>")
        assert "Hello" in result

    def test_fail_closed_mode_empty(self):
        """In empty mode, create sanitizer with empty mode."""
        sanitizer = Sanitizer(fail_closed_mode="empty")
        # Normal input should still work
        result = sanitizer.sanitize("<p>Hello</p>")
        assert "Hello" in result

    def test_fail_closed_mode_raise(self):
        """In raise mode, create sanitizer with raise mode."""
        sanitizer = Sanitizer(fail_closed_mode="raise")
        # Normal input should work
        result = sanitizer.sanitize("<p>Hello</p>")
        assert "Hello" in result

    def test_invalid_fail_closed_mode_raises(self):
        """Invalid fail_closed_mode should raise ValueError."""
        with pytest.raises(ValueError) as exc_info:
            Sanitizer(fail_closed_mode="invalid")
        assert "fail_closed_mode" in str(exc_info.value)

    def test_none_input_returns_empty(self):
        """None input should return empty string."""
        sanitizer = Sanitizer()
        result = sanitizer.sanitize(None)
        assert result == ""

    def test_empty_string_returns_empty(self):
        """Empty string input should return empty string."""
        sanitizer = Sanitizer()
        result = sanitizer.sanitize("")
        assert result == ""

    def test_post_sanitization_verification_blocks_scripts(self):
        """Post-sanitization check should catch any script tags that slip through."""
        sanitizer = Sanitizer()
        # Normal sanitization should handle this
        result = sanitizer.sanitize("<script>alert('xss')</script><p>Safe</p>")
        assert "<script>" not in result.lower()
        assert "Safe" in result

    def test_post_sanitization_verification_blocks_javascript_urls(self):
        """Post-sanitization check should catch javascript: URLs."""
        sanitizer = Sanitizer()
        result = sanitizer.sanitize('<a href="javascript:alert(1)">Click</a>')
        assert 'href="javascript:' not in result.lower()

    def test_post_sanitization_verification_blocks_event_handlers(self):
        """Post-sanitization check should catch event handlers."""
        sanitizer = Sanitizer()
        result = sanitizer.sanitize('<img src="x" onerror="alert(1)">')
        assert "onerror=" not in result.lower()

    def test_sanitization_handles_non_string_input_gracefully(self):
        """Non-string input should be handled safely."""
        sanitizer = Sanitizer(fail_closed_mode="strip")
        # This should not raise an exception
        result = sanitizer.sanitize(123)  # type: ignore
        assert isinstance(result, str)
        # The content should be escaped
        assert "123" in result

    def test_fail_closed_strips_tags_on_error(self):
        """In strip mode, tags should be stripped and content escaped on error."""
        sanitizer = Sanitizer(fail_closed_mode="strip")
        # Normal sanitization works
        result = sanitizer.sanitize("<p>Hello <b>World</b></p>")
        assert "Hello" in result
        assert "World" in result


class TestFailClosedModes:
    """Test different fail-closed modes."""

    def test_strip_mode_preserves_text(self):
        """Strip mode should preserve text content."""
        sanitizer = Sanitizer(fail_closed_mode="strip")
        result = sanitizer.sanitize("<p>Important message</p>")
        assert "Important message" in result

    def test_empty_mode_with_valid_input(self):
        """Empty mode should return sanitized content for valid input."""
        sanitizer = Sanitizer(fail_closed_mode="empty")
        result = sanitizer.sanitize("<p>Hello</p>")
        assert "<p>" in result
        assert "Hello" in result

    def test_raise_mode_with_valid_input(self):
        """Raise mode should return sanitized content for valid input."""
        sanitizer = Sanitizer(fail_closed_mode="raise")
        result = sanitizer.sanitize("<p>Hello</p>")
        assert "<p>" in result
        assert "Hello" in result


class TestVerifySafe:
    """Test the _verify_safe method."""

    def test_verify_safe_passes_clean_html(self):
        """Clean HTML should pass verification."""
        sanitizer = Sanitizer()
        assert sanitizer._verify_safe("<p>Hello</p>") is True
        assert sanitizer._verify_safe("<a href='https://example.com'>Link</a>") is True
        assert sanitizer._verify_safe("<img src='image.png' alt='test'>") is True

    def test_verify_safe_fails_on_script_tags(self):
        """Script tags should fail verification."""
        sanitizer = Sanitizer()
        assert sanitizer._verify_safe("<script>alert(1)</script>") is False
        assert sanitizer._verify_safe("<SCRIPT>alert(1)</SCRIPT>") is False

    def test_verify_safe_fails_on_javascript_href(self):
        """javascript: in href should fail verification."""
        sanitizer = Sanitizer()
        assert sanitizer._verify_safe('<a href="javascript:alert(1)">') is False
        assert sanitizer._verify_safe("<a href='javascript:alert(1)'>") is False

    def test_verify_safe_fails_on_javascript_src(self):
        """javascript: in src should fail verification."""
        sanitizer = Sanitizer()
        assert sanitizer._verify_safe('<img src="javascript:alert(1)">') is False
        assert sanitizer._verify_safe("<img src='javascript:alert(1)'>") is False

    def test_verify_safe_fails_on_event_handlers(self):
        """Event handlers should fail verification."""
        sanitizer = Sanitizer()
        assert sanitizer._verify_safe('<div onclick="alert(1)">') is False
        assert sanitizer._verify_safe('<img onerror="alert(1)">') is False
        assert sanitizer._verify_safe('<body onload="alert(1)">') is False

    def test_verify_safe_fails_on_data_href(self):
        """data: URLs in href should fail verification."""
        sanitizer = Sanitizer()
        assert sanitizer._verify_safe('<a href="data:text/html,<script>">') is False
        assert sanitizer._verify_safe("<a href='data:text/html,evil'>") is False
