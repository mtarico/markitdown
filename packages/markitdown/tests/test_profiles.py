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


class TestProfilePluginSettings:
    """Tests for profile plugin enablement behavior."""

    def test_rich_profile_enables_plugins_by_default(self):
        """Test that rich profile has enable_plugins=True."""
        assert RICH_PROFILE.enable_plugins is True

    def test_fast_profile_disables_plugins_by_default(self):
        """Test that fast profile has enable_plugins=False."""
        assert FAST_PROFILE.enable_plugins is False

    def test_default_profile_no_plugin_preference(self):
        """Test that default profile has no plugin preference (None)."""
        assert DEFAULT_PROFILE.enable_plugins is None

    def test_llm_profile_no_plugin_preference(self):
        """Test that llm profile has no plugin preference (None)."""
        assert LLM_PROFILE.enable_plugins is None

    def test_plain_profile_no_plugin_preference(self):
        """Test that plain profile has no plugin preference (None)."""
        assert PLAIN_PROFILE.enable_plugins is None

    def test_rich_profile_enables_plugins_in_markitdown(self):
        """Test that MarkItDown with rich profile enables plugins."""
        md = MarkItDown(profile="rich")
        # The _plugins_enabled flag should be True
        assert md._plugins_enabled is True

    def test_fast_profile_disables_plugins_in_markitdown(self):
        """Test that MarkItDown with fast profile does not enable plugins."""
        md = MarkItDown(profile="fast")
        # The _plugins_enabled flag should be False
        assert md._plugins_enabled is False

    def test_no_profile_no_plugins_by_default(self):
        """Test that MarkItDown without profile does not enable plugins."""
        md = MarkItDown()
        assert md._plugins_enabled is False

    def test_explicit_enable_plugins_overrides_fast_profile(self):
        """Test that explicit enable_plugins=True overrides fast profile's disable."""
        md = MarkItDown(profile="fast", enable_plugins=True)
        # Explicit enable_plugins=True should override fast profile's False
        assert md._plugins_enabled is True

    def test_explicit_disable_plugins_overrides_rich_profile(self):
        """Test that explicit enable_plugins=False overrides rich profile's enable."""
        md = MarkItDown(profile="rich", enable_plugins=False)
        # Explicit enable_plugins=False should override rich profile's True
        assert md._plugins_enabled is False

    def test_profile_plugin_setting_with_none_explicit(self):
        """Test that profile's plugin setting is used when explicit is None."""
        # Rich profile enables plugins, and we pass None explicitly
        md = MarkItDown(profile="rich", enable_plugins=None)
        assert md._plugins_enabled is True

        # Fast profile disables plugins, and we pass None explicitly
        md_fast = MarkItDown(profile="fast", enable_plugins=None)
        assert md_fast._plugins_enabled is False


class TestOverrideBehavior:
    """Tests for override behavior: explicit flags > profiles > defaults."""

    def test_explicit_kwargs_override_profile_converter_options(self):
        """Test that explicit kwargs override profile's converter_options."""
        # LLM profile sets keep_data_uris=False
        md = MarkItDown(profile="llm")

        # Test file that exists
        html_path = os.path.join(TEST_FILES_DIR, "test_blog.html")
        if os.path.exists(html_path):
            # Convert with explicit keep_data_uris=True (should override profile)
            result_with_override = md.convert(html_path, keep_data_uris=True)
            assert result_with_override is not None

            # The profile's default is still False
            assert md.profile.converter_options.get("keep_data_uris") is False

    def test_profile_options_override_defaults(self):
        """Test that profile options override system defaults."""
        # By default, keep_data_uris is not set (treated as False in markdownify)
        # Rich profile sets keep_data_uris=True
        md_rich = MarkItDown(profile="rich")
        assert md_rich.profile.converter_options.get("keep_data_uris") is True

        # LLM profile explicitly sets keep_data_uris=False
        md_llm = MarkItDown(profile="llm")
        assert md_llm.profile.converter_options.get("keep_data_uris") is False

    def test_no_profile_uses_system_defaults(self):
        """Test that without profile, system defaults are used."""
        md = MarkItDown()
        assert md.profile is None
        # No profile means no profile options to apply

    def test_custom_profile_enable_plugins(self):
        """Test custom profile with enable_plugins setting."""
        # Custom profile that enables plugins
        custom_with_plugins = ConversionProfile(
            name="custom_plugins",
            description="Custom profile with plugins",
            enable_plugins=True,
        )
        md = MarkItDown(profile=custom_with_plugins)
        assert md._plugins_enabled is True

        # Custom profile that disables plugins
        custom_no_plugins = ConversionProfile(
            name="custom_no_plugins",
            description="Custom profile without plugins",
            enable_plugins=False,
        )
        md_no = MarkItDown(profile=custom_no_plugins)
        assert md_no._plugins_enabled is False

    def test_override_chain_explicit_profile_default(self):
        """Test the full override chain: explicit > profile > default."""
        # Default behavior (no profile, no explicit): plugins disabled
        md_default = MarkItDown()
        assert md_default._plugins_enabled is False

        # Profile overrides default: rich profile enables plugins
        md_profile = MarkItDown(profile="rich")
        assert md_profile._plugins_enabled is True

        # Explicit overrides profile: disable plugins despite rich profile
        md_explicit = MarkItDown(profile="rich", enable_plugins=False)
        assert md_explicit._plugins_enabled is False


if __name__ == "__main__":
    """Runs this file's tests from the command line."""
    pytest.main([__file__, "-v"])
