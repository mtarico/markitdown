# markitdown-html

Convert Markdown to sanitized HTML.

## Installation

```bash
pip install markitdown-html
```

## Usage

### Basic Conversion

```python
from markitdown_html import MarkdownToHtml

converter = MarkdownToHtml()
result = converter.convert("# Hello\n\n**Bold** text with a [link](https://example.com)")
print(result.html)
```

Output:
```html
<h1>Hello</h1>
<p><strong>Bold</strong> text with a <a href="https://example.com">link</a></p>
```

### With Custom Options

```python
from markitdown_html import MarkdownToHtml, ConversionOptions, SanitizationOptions

converter = MarkdownToHtml(
    conversion_options=ConversionOptions(
        tables=True,
        task_lists=True,
        strikethrough=True,
    ),
    sanitization_options=SanitizationOptions(
        allowed_url_schemes={"https"},  # Only allow https URLs
    ),
)

result = converter.convert("""
# Task List

- [x] Completed task
- [ ] Pending task

| Header 1 | Header 2 |
|----------|----------|
| Cell 1   | Cell 2   |
""")
```

### Standalone Sanitizer

```python
from markitdown_html import Sanitizer

sanitizer = Sanitizer()
safe_html = sanitizer.sanitize("<script>alert('xss')</script><p>Hello</p>")
print(safe_html)  # <p>Hello</p>
```

### Disable Sanitization (Use with Caution)

```python
converter = MarkdownToHtml(sanitize=False)
result = converter.convert("# Unsanitized Output")
```

## API Reference

### MarkdownToHtml

Main converter class.

**Constructor Parameters:**
- `conversion_options` (ConversionOptions, optional): Options for Markdown parsing
- `sanitization_options` (SanitizationOptions, optional): Options for HTML sanitization
- `sanitize` (bool, default=True): Whether to sanitize output HTML

**Methods:**
- `convert(markdown: str) -> ConversionResult`: Convert Markdown string to HTML
- `convert_file(path: str) -> ConversionResult`: Convert a Markdown file to HTML

### ConversionResult

Result object returned by conversion methods.

**Attributes:**
- `html` (str): The converted HTML
- `title` (str | None): Document title extracted from the first h1, if present

### ConversionOptions

Options for Markdown parsing.

**Attributes:**
- `tables` (bool, default=True): Enable table support
- `strikethrough` (bool, default=True): Enable strikethrough (`~~text~~`)
- `task_lists` (bool, default=True): Enable task lists (`- [ ] item`)
- `footnotes` (bool, default=False): Enable footnotes

### SanitizationOptions

Options for HTML sanitization.

**Attributes:**
- `allowed_tags` (set[str] | None): Allowed HTML tags (None = default safe set)
- `allowed_attributes` (dict | None): Allowed attributes per tag (None = default safe set)
- `allowed_url_schemes` (set[str], default={"http", "https", "mailto"}): Allowed URL schemes
- `strip_comments` (bool, default=True): Remove HTML comments

### Sanitizer

Standalone HTML sanitizer using nh3 with fail-closed behavior.

**Constructor Parameters:**
- `options` (SanitizationOptions, optional): Sanitization options
- `fail_closed_mode` (str, default="strip"): Behavior when sanitization fails:
  - `"strip"`: Return input with all HTML tags stripped and escaped (safest)
  - `"empty"`: Return empty string
  - `"raise"`: Raise `SanitizationError`

**Methods:**
- `sanitize(html: str) -> str`: Sanitize HTML string

### SanitizationError

Exception raised when sanitization fails and `fail_closed_mode="raise"`.

```python
from markitdown_html import Sanitizer, SanitizationError

sanitizer = Sanitizer(fail_closed_mode="raise")
try:
    result = sanitizer.sanitize(untrusted_html)
except SanitizationError as e:
    # Handle sanitization failure
    pass
```

## Security

This library sanitizes HTML output by default to prevent XSS attacks.

### Fail-Closed Design

The sanitizer implements a **fail-closed** security model:
- If sanitization succeeds, returns the sanitized HTML
- If sanitization fails for any reason (library error, unexpected input, etc.),
  it returns a safe fallback rather than potentially unsafe content
- Post-sanitization verification ensures no dangerous patterns slip through

This ensures that even in the event of unexpected errors, potentially malicious
content cannot pass through unsanitized.

### Protections

The sanitizer:

- Removes dangerous tags (`<script>`, `<style>`, `<iframe>`, etc.)
- Strips event handler attributes (`onclick`, `onerror`, etc.)
- Blocks dangerous URL schemes (`javascript:`, `data:`, etc.)
- Removes HTML comments

Only disable sanitization if you fully trust the input source and understand the risks.

## License

MIT
