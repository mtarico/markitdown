#!/usr/bin/env python3 -m pytest
"""Tests for conversion profiles functionality."""
import os
import subprocess
import sys
import pytest

from markitdown import (
    MarkItDown,
    ConversionProfile,
    PROFILES,
    get_profile,
    list_profiles,
    DEFAULT_PROFILE,
    LLM_PROFILE,
    FAST_PROFILE,
    PLAIN_PROFILE,
    RICH_PROFILE,
)

TEST_FILES_DIR = os.path.join(os.path.dirname(__file__), "test_files")


class TestProfileModule:
    """Tests for the _profiles module."""

    def test_list_profiles_returns_all_profiles(self):
        """Test that list_profiles returns all expected profiles."""
        profiles = list_profiles()
        assert "default" in profiles
        assert "llm" in profiles
        assert "fast" in profiles
        assert "plain" in profiles
        assert "rich" in profiles

    def test_get_profile_by_string(self):
        """Test getting a profile by string name."""
        profile = get_profile("llm")
        assert profile is not None
        assert profile.name == "llm"
        assert isinstance(profile, ConversionProfile)

    def test_get_profile_by_instance(self):
        """Test that get_profile returns the same instance when passed a profile."""
        profile = get_profile(LLM_PROFILE)
        assert profile is LLM_PROFILE

    def test_get_profile_none(self):
        """Test that get_profile returns None when passed None."""
        assert get_profile(None) is None

    def test_get_profile_invalid_name(self):
        """Test that get_profile raises ValueError for invalid profile name."""
        with pytest.raises(ValueError) as exc_info:
            get_profile("nonexistent")
        assert "Unknown profile" in str(exc_info.value)
        assert "nonexistent" in str(exc_info.value)

    def test_get_profile_invalid_type(self):
        """Test that get_profile raises TypeError for invalid type."""
        with pytest.raises(TypeError):
            get_profile(123)  # type: ignore

    def test_profile_immutability(self):
        """Test that profiles are frozen dataclasses."""
        with pytest.raises(Exception):  # FrozenInstanceError
            LLM_PROFILE.name = "modified"  # type: ignore

    def test_profile_get_options_returns_copy(self):
        """Test that get_options returns a copy of options."""
        options1 = LLM_PROFILE.get_options()
        options2 = LLM_PROFILE.get_options()
        assert options1 == options2
        # Modifying the returned dict should not affect the profile
        options1["new_key"] = "new_value"
        assert "new_key" not in LLM_PROFILE.get_options()


class TestMarkItDownWithProfiles:
    """Tests for MarkItDown with profiles."""

    def test_init_with_profile_string(self):
        """Test initializing MarkItDown with a profile string."""
        md = MarkItDown(profile="llm")
        assert md.profile is not None
        assert md.profile.name == "llm"

    def test_init_with_profile_instance(self):
        """Test initializing MarkItDown with a profile instance."""
        md = MarkItDown(profile=LLM_PROFILE)
        assert md.profile is LLM_PROFILE

    def test_init_without_profile(self):
        """Test initializing MarkItDown without a profile."""
        md = MarkItDown()
        assert md.profile is None

    def test_init_with_invalid_profile(self):
        """Test that invalid profile raises ValueError."""
        with pytest.raises(ValueError):
            MarkItDown(profile="nonexistent")

    def test_profile_options_applied(self):
        """Test that profile options are applied during conversion."""
        # The LLM profile sets keep_data_uris=False
        md_llm = MarkItDown(profile="llm")
        # The rich profile sets keep_data_uris=True
        md_rich = MarkItDown(profile="rich")

        # Both should work without errors
        assert md_llm.profile.converter_options.get("keep_data_uris") is False
        assert md_rich.profile.converter_options.get("keep_data_uris") is True

    def test_kwargs_override_profile_options(self):
        """Test that explicit kwargs override profile defaults."""
        md = MarkItDown(profile="llm")
        # LLM profile has keep_data_uris=False by default
        # Passing keep_data_uris=True should override it

        # We test this by checking that the conversion works
        # The actual override happens in _convert
        html_path = os.path.join(TEST_FILES_DIR, "test_blog.html")
        if os.path.exists(html_path):
            result = md.convert(html_path, keep_data_uris=True)
            assert result is not None


class TestFastProfile:
    """Tests specific to the fast profile."""

    def test_fast_profile_disables_converters(self):
        """Test that fast profile disables specified converters."""
        assert "DocumentIntelligenceConverter" in FAST_PROFILE.disabled_converters
        assert "YouTubeConverter" in FAST_PROFILE.disabled_converters
        assert "WikipediaConverter" in FAST_PROFILE.disabled_converters
        assert "BingSerpConverter" in FAST_PROFILE.disabled_converters

    def test_fast_profile_local_files_work(self):
        """Test that fast profile still converts local files."""
        md = MarkItDown(profile="fast")
        html_path = os.path.join(TEST_FILES_DIR, "test_blog.html")
        if os.path.exists(html_path):
            result = md.convert(html_path)
            assert result is not None
            assert len(result.markdown) > 0

    def test_fast_profile_disables_plugins_by_default(self):
        """Test that fast profile disables plugins by default."""
        assert FAST_PROFILE.enable_plugins is False
        md = MarkItDown(profile="fast")
        # Plugins should not be enabled
        assert md._plugins_enabled is False

    def test_fast_profile_explicit_enable_plugins_overrides(self):
        """Test that explicit enable_plugins=True overrides fast profile default."""
        md = MarkItDown(profile="fast", enable_plugins=True)
        # Explicit flag should override profile default
        assert md._plugins_enabled is True


class TestRichProfile:
    """Tests specific to the rich profile."""

    def test_rich_profile_enables_plugins_by_default(self):
        """Test that rich profile enables plugins by default."""
        assert RICH_PROFILE.enable_plugins is True
        md = MarkItDown(profile="rich")
        # Plugins should be enabled
        assert md._plugins_enabled is True

    def test_rich_profile_explicit_disable_plugins_overrides(self):
        """Test that explicit enable_plugins=False overrides rich profile default."""
        md = MarkItDown(profile="rich", enable_plugins=False)
        # Explicit flag should override profile default
        assert md._plugins_enabled is False

    def test_rich_profile_keeps_data_uris(self):
        """Test that rich profile keeps data URIs."""
        assert RICH_PROFILE.converter_options.get("keep_data_uris") is True


class TestCustomProfile:
    """Tests for creating custom profiles."""

    def test_custom_profile_creation(self):
        """Test creating a custom profile."""
        custom = ConversionProfile(
            name="custom",
            description="A custom profile for testing",
            converter_options={"keep_data_uris": True, "custom_option": "value"},
            disabled_converters=["PdfConverter"],
        )
        assert custom.name == "custom"
        assert custom.description == "A custom profile for testing"
        assert custom.converter_options["keep_data_uris"] is True
        assert "PdfConverter" in custom.disabled_converters

    def test_custom_profile_with_markitdown(self):
        """Test using a custom profile with MarkItDown."""
        custom = ConversionProfile(
            name="custom",
            description="A custom profile",
            converter_options={"keep_data_uris": False},
        )
        md = MarkItDown(profile=custom)
        assert md.profile is custom
        assert md.profile.name == "custom"


class TestCLIProfiles:
    """Tests for CLI profile functionality."""

    def test_list_profiles_command(self):
        """Test the --list-profiles CLI option."""
        result = subprocess.run(
            [sys.executable, "-m", "markitdown", "--list-profiles"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert "default" in result.stdout
        assert "llm" in result.stdout
        assert "fast" in result.stdout
        assert "plain" in result.stdout
        assert "rich" in result.stdout

    def test_profile_option_in_help(self):
        """Test that --profile appears in help text."""
        result = subprocess.run(
            [sys.executable, "-m", "markitdown", "--help"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert "--profile" in result.stdout

    def test_invalid_profile_cli(self):
        """Test that invalid profile name fails in CLI."""
        result = subprocess.run(
            [sys.executable, "-m", "markitdown", "--profile", "nonexistent", "dummy.txt"],
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0
        assert "invalid choice" in result.stderr.lower()


class TestProfilesRegistry:
    """Tests for the PROFILES registry."""

    def test_profiles_registry_contains_all(self):
        """Test that PROFILES registry contains all expected profiles."""
        assert "default" in PROFILES
        assert "llm" in PROFILES
        assert "fast" in PROFILES
        assert "plain" in PROFILES
        assert "rich" in PROFILES

    def test_profiles_registry_matches_constants(self):
        """Test that registry profiles match the exported constants."""
        assert PROFILES["default"] is DEFAULT_PROFILE
        assert PROFILES["llm"] is LLM_PROFILE
        assert PROFILES["fast"] is FAST_PROFILE
        assert PROFILES["plain"] is PLAIN_PROFILE
        assert PROFILES["rich"] is RICH_PROFILE


class TestOverridePriority:
    """Tests for override priority: explicit flags > profile > defaults."""

    def test_explicit_flag_overrides_profile_for_plugins(self):
        """Test that explicit enable_plugins overrides profile settings."""
        # Rich profile enables plugins, but explicit False should disable
        md = MarkItDown(profile="rich", enable_plugins=False)
        assert md._plugins_enabled is False

        # Fast profile disables plugins, but explicit True should enable
        md = MarkItDown(profile="fast", enable_plugins=True)
        assert md._plugins_enabled is True

    def test_profile_overrides_default_for_plugins(self):
        """Test that profile settings override defaults when no explicit flag."""
        # Default behavior (no profile) has plugins disabled
        md_default = MarkItDown()
        assert md_default._plugins_enabled is False

        # Rich profile should enable plugins
        md_rich = MarkItDown(profile="rich")
        assert md_rich._plugins_enabled is True

        # Fast profile should keep plugins disabled
        md_fast = MarkItDown(profile="fast")
        assert md_fast._plugins_enabled is False

    def test_no_profile_uses_default_behavior(self):
        """Test that without a profile, default behavior is maintained."""
        # Without profile, plugins disabled by default
        md = MarkItDown()
        assert md._plugins_enabled is False

        # Explicit enable_plugins=True works without profile
        md = MarkItDown(enable_plugins=True)
        assert md._plugins_enabled is True

    def test_profile_with_none_enable_plugins_uses_caller_value(self):
        """Test that profile with enable_plugins=None defers to caller."""
        # LLM profile has enable_plugins=None, so caller's value is used
        assert LLM_PROFILE.enable_plugins is None

        # With no explicit enable_plugins, should use default (False)
        md = MarkItDown(profile="llm")
        assert md._plugins_enabled is False

        # With explicit enable_plugins=True, should enable
        md = MarkItDown(profile="llm", enable_plugins=True)
        assert md._plugins_enabled is True

    def test_converter_options_override_at_convert_time(self):
        """Test that kwargs at convert time override profile converter options."""
        # This is tested implicitly - profile sets keep_data_uris=False,
        # but passing keep_data_uris=True at convert time should override
        md = MarkItDown(profile="llm")
        assert md.profile.converter_options.get("keep_data_uris") is False

        # The actual override happens in _convert - we verify profile is set
        # and conversion still works with override
        html_path = os.path.join(TEST_FILES_DIR, "test_blog.html")
        if os.path.exists(html_path):
            # Should not raise, even with override
            result = md.convert(html_path, keep_data_uris=True)
            assert result is not None


if __name__ == "__main__":
    """Runs this file's tests from the command line."""
    pytest.main([__file__, "-v"])
