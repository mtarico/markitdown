# SPDX-FileCopyrightText: 2024-present Adam Fourney <adamfo@microsoft.com>
#
# SPDX-License-Identifier: MIT

"""
XSS (Cross-Site Scripting) security tests.

These tests ensure that the sanitizer properly blocks common XSS attack vectors
based on OWASP guidelines and known attack patterns.
"""

import pytest

from markitdown_html import MarkdownToHtml, Sanitizer


class TestScriptInjection:
    """Test script tag injection prevention."""

    @pytest.mark.parametrize("malicious_input", [
        "<script>alert('xss')</script>",
        "<SCRIPT>alert('xss')</SCRIPT>",
        "<ScRiPt>alert('xss')</ScRiPt>",
        "<script src='https://evil.com/evil.js'></script>",
        "<script type='text/javascript'>alert('xss')</script>",
        "<script>document.cookie</script>",
        "<script>eval('alert(1)')</script>",
    ])
    def test_script_tag_removed(self, malicious_input):
        sanitizer = Sanitizer()
        result = sanitizer.sanitize(malicious_input)
        assert "<script" not in result.lower()
        assert "</script" not in result.lower()

    def test_script_in_markdown_conversion(self):
        converter = MarkdownToHtml()
        result = converter.convert("<script>alert('xss')</script>Normal text")
        assert "<script" not in result.html.lower()
        assert "Normal text" in result.html


class TestEventHandlerInjection:
    """Test event handler attribute injection prevention."""

    @pytest.mark.parametrize("malicious_input,event_handler", [
        ('<img src="x" onerror="alert(\'xss\')">', "onerror"),
        ('<img src="valid.png" onload="alert(\'xss\')">', "onload"),
        ('<body onload="alert(\'xss\')">', "onload"),
        ('<div onclick="alert(\'xss\')">Click</div>', "onclick"),
        ('<div ondblclick="alert(\'xss\')">Double click</div>', "ondblclick"),
        ('<input onfocus="alert(\'xss\')">', "onfocus"),
        ('<input onblur="alert(\'xss\')">', "onblur"),
        ('<form onsubmit="alert(\'xss\')">', "onsubmit"),
        ('<div onmouseover="alert(\'xss\')">Hover</div>', "onmouseover"),
        ('<div onmouseout="alert(\'xss\')">Leave</div>', "onmouseout"),
        ('<div onmousedown="alert(\'xss\')">Press</div>', "onmousedown"),
        ('<div onmouseup="alert(\'xss\')">Release</div>', "onmouseup"),
        ('<div onkeydown="alert(\'xss\')">Type</div>', "onkeydown"),
        ('<div onkeyup="alert(\'xss\')">Release</div>', "onkeyup"),
        ('<div onkeypress="alert(\'xss\')">Press</div>', "onkeypress"),
        ('<select onchange="alert(\'xss\')">', "onchange"),
        ('<div oncontextmenu="alert(\'xss\')">Right-click</div>', "oncontextmenu"),
        ('<marquee onstart="alert(\'xss\')">Text</marquee>', "onstart"),
        ('<video onended="alert(\'xss\')">', "onended"),
        ('<audio onerror="alert(\'xss\')">', "onerror"),
    ])
    def test_event_handler_removed(self, malicious_input, event_handler):
        sanitizer = Sanitizer()
        result = sanitizer.sanitize(malicious_input)
        assert event_handler not in result.lower()


class TestJavaScriptURLInjection:
    """Test javascript: URL injection prevention."""

    @pytest.mark.parametrize("malicious_input", [
        '<a href="javascript:alert(\'xss\')">Click</a>',
        '<a href="JAVASCRIPT:alert(\'xss\')">Click</a>',
        '<a href="JavaScript:alert(\'xss\')">Click</a>',
        '<a href="javascript:document.cookie">Cookie</a>',
        '<a href="javascript:void(0)">Void</a>',
        '<a href="  javascript:alert(\'xss\')">Spaces</a>',
        '<a href="&#106;avascript:alert(\'xss\')">Encoded</a>',
        '<a href="&#x6A;avascript:alert(\'xss\')">Hex</a>',
        '<img src="javascript:alert(\'xss\')">',
        '<iframe src="javascript:alert(\'xss\')">',
    ])
    def test_javascript_url_blocked(self, malicious_input):
        sanitizer = Sanitizer()
        result = sanitizer.sanitize(malicious_input)
        assert "javascript:" not in result.lower()


class TestDataURLInjection:
    """Test data: URL injection prevention."""

    @pytest.mark.parametrize("malicious_input", [
        '<a href="data:text/html,<script>alert(\'xss\')</script>">Data</a>',
        '<a href="data:text/html;base64,PHNjcmlwdD5hbGVydCgneHNzJyk8L3NjcmlwdD4=">Base64</a>',
        '<img src="data:image/svg+xml,<svg onload=alert(\'xss\')>">',
        '<iframe src="data:text/html,<script>alert(\'xss\')</script>">',
        '<object data="data:text/html,<script>alert(\'xss\')</script>">',
        '<embed src="data:text/html,<script>alert(\'xss\')</script>">',
    ])
    def test_data_url_blocked(self, malicious_input):
        sanitizer = Sanitizer()
        result = sanitizer.sanitize(malicious_input)
        # Either the data: URL is removed or the entire element is removed
        assert "data:text/html" not in result.lower()
        assert "<script>" not in result.lower()


class TestSVGInjection:
    """Test SVG-based XSS prevention."""

    @pytest.mark.parametrize("malicious_input", [
        '<svg onload="alert(\'xss\')"></svg>',
        '<svg><script>alert("xss")</script></svg>',
        '<svg><a xlink:href="javascript:alert(\'xss\')">Click</a></svg>',
        '<svg><foreignObject><script>alert("xss")</script></foreignObject></svg>',
        '<svg><animate onbegin="alert(\'xss\')" attributeName="x" dur="1s"></animate></svg>',
        '<svg><set onbegin="alert(\'xss\')" attributeName="x" to="1"></set></svg>',
    ])
    def test_svg_xss_blocked(self, malicious_input):
        sanitizer = Sanitizer()
        result = sanitizer.sanitize(malicious_input)
        assert "onload" not in result.lower()
        assert "onbegin" not in result.lower()
        assert "<script>" not in result.lower()
        assert "javascript:" not in result.lower()


class TestCSSInjection:
    """Test CSS-based XSS prevention."""

    @pytest.mark.parametrize("malicious_input", [
        '<style>body { background: url("javascript:alert(\'xss\')"); }</style>',
        '<div style="background:url(javascript:alert(\'xss\'))">CSS</div>',
        '<div style="behavior:url(malicious.htc)">IE behavior</div>',
        '<div style="-moz-binding:url(malicious.xml)">Firefox binding</div>',
        '<div style="expression(alert(\'xss\'))">IE expression</div>',
    ])
    def test_css_xss_blocked(self, malicious_input):
        sanitizer = Sanitizer()
        result = sanitizer.sanitize(malicious_input)
        assert "<style>" not in result.lower()
        assert "javascript:" not in result.lower()
        assert "expression(" not in result.lower()


class TestEncodingBypass:
    """Test encoding bypass prevention."""

    @pytest.mark.parametrize("malicious_input", [
        '<a href="&#106;&#97;&#118;&#97;&#115;&#99;&#114;&#105;&#112;&#116;&#58;alert(1)">Decimal</a>',
        '<a href="&#x6A;&#x61;&#x76;&#x61;&#x73;&#x63;&#x72;&#x69;&#x70;&#x74;&#x3A;alert(1)">Hex</a>',
        '<img src=x onerror=&#97;&#108;&#101;&#114;&#116;(1)>',
        '<script>\\u0061\\u006c\\u0065\\u0072\\u0074(1)</script>',
    ])
    def test_encoding_bypass_blocked(self, malicious_input):
        sanitizer = Sanitizer()
        result = sanitizer.sanitize(malicious_input)
        assert "<script>" not in result.lower()
        assert "onerror" not in result.lower()
        # Check that javascript: URL doesn't appear after decoding
        assert "javascript:" not in result.lower()


class TestHTMLInjection:
    """Test HTML injection vectors."""

    @pytest.mark.parametrize("malicious_input", [
        '<img src=x onerror=alert(1)//>',
        '<img/src=x onerror=alert(1)>',
        '<img src=x onerror=alert(1)//comment>',
        '"><script>alert(1)</script>',
        '\'><script>alert(1)</script>',
        '</title><script>alert(1)</script>',
        '</textarea><script>alert(1)</script>',
        '<img """><script>alert(1)</script>">',
    ])
    def test_html_injection_blocked(self, malicious_input):
        sanitizer = Sanitizer()
        result = sanitizer.sanitize(malicious_input)
        assert "<script>" not in result.lower()
        assert "onerror" not in result.lower()


class TestMiscXSSVectors:
    """Test miscellaneous XSS vectors."""

    @pytest.mark.parametrize("malicious_input,dangerous_pattern", [
        ('<meta http-equiv="refresh" content="0;url=javascript:alert(1)">', "javascript:"),
        ('<base href="javascript:alert(1)//">', "javascript:"),
        ('<link rel="import" href="javascript:alert(1)">', "javascript:"),
        ('<math><maction actiontype="statusline#http://evil?">click</maction></math>', "actiontype"),
        ('<isindex action="javascript:alert(1)">', "javascript:"),
        ('<input type="image" src="javascript:alert(1)">', "javascript:"),
        ('<bgsound src="javascript:alert(1)">', "javascript:"),
        ('<br size="&{alert(1)}">', "alert"),
        ('<table background="javascript:alert(1)"></table>', "javascript:"),
    ])
    def test_misc_xss_blocked(self, malicious_input, dangerous_pattern):
        sanitizer = Sanitizer()
        result = sanitizer.sanitize(malicious_input)
        assert dangerous_pattern not in result.lower()


class TestMarkdownConversionXSS:
    """Test XSS prevention during Markdown conversion."""

    def test_markdown_with_html_injection(self):
        converter = MarkdownToHtml()

        # Test markdown with embedded malicious HTML
        test_cases = [
            ("# Title <script>alert('xss')</script>", "<script>"),
            ("**Bold** <img onerror='alert(1)'>", "onerror"),
            ("Normal text <iframe src='evil.com'>", "<iframe"),
        ]

        for markdown, dangerous in test_cases:
            result = converter.convert(markdown)
            assert dangerous not in result.html.lower(), f"Failed for: {markdown}"

    def test_javascript_url_in_markdown_link(self):
        """Test that javascript: URLs in markdown links are handled safely."""
        converter = MarkdownToHtml()

        # Markdown-it doesn't convert javascript: URLs to actual links,
        # which is the safe behavior. The text appears as-is, not as a link.
        result = converter.convert("[Link](javascript:alert('xss'))")

        # The crucial thing is that there's no actual clickable link
        # href="javascript:" is the dangerous pattern
        assert 'href="javascript:' not in result.html.lower()

    def test_safe_markdown_passes(self):
        converter = MarkdownToHtml()

        # These should pass through safely
        safe_cases = [
            "# Normal Heading",
            "**Bold text**",
            "*Italic text*",
            "[Safe Link](https://example.com)",
            "![Image](https://example.com/image.png)",
            "`code`",
            "```\ncode block\n```",
            "> Blockquote",
            "- List item",
        ]

        for markdown in safe_cases:
            result = converter.convert(markdown)
            # Should contain the content without dangerous elements
            assert "<script>" not in result.html.lower()
            assert "onerror" not in result.html.lower()
            assert "javascript:" not in result.html.lower()


class TestIntegration:
    """Integration tests for sanitization in full conversion flow."""

    def test_complex_document_sanitized(self):
        converter = MarkdownToHtml()

        malicious_doc = """
# Welcome <script>alert('title')</script>

This is a **bold** paragraph with <img onerror="alert('img')"> an image.

- Item 1 <script>alert('list')</script>
- Item 2

[Click me](javascript:alert('link'))

> Quote <script>alert('quote')</script>

```python
# This is code, <script> tags here are just text
print("hello")
```
"""
        result = converter.convert(malicious_doc)

        # All scripts should be removed
        assert "<script>" not in result.html.lower()
        assert "</script>" not in result.html.lower()

        # Event handlers should be removed
        assert "onerror" not in result.html.lower()

        # javascript: URLs in href attributes should be removed
        # Note: plain text "javascript:" is not dangerous, only href="javascript:" is
        assert 'href="javascript:' not in result.html.lower()

        # But legitimate content should remain
        assert "Welcome" in result.html
        assert "<strong>" in result.html or "<b>" in result.html
        assert "bold" in result.html
        assert "Item 1" in result.html
        assert "Quote" in result.html

    def test_sanitization_preserves_structure(self):
        converter = MarkdownToHtml()

        markdown = """
# Title

Paragraph with [link](https://safe.com).

| Header 1 | Header 2 |
|----------|----------|
| Cell 1   | Cell 2   |

- List item 1
- List item 2
"""
        result = converter.convert(markdown)

        # Structure should be preserved
        assert "<h1>" in result.html
        assert "<p>" in result.html
        assert "<a" in result.html
        assert "href=" in result.html
        assert "<table>" in result.html
        assert "<ul>" in result.html
        assert "<li>" in result.html
