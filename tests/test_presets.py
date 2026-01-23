# ABOUTME: Unit tests for preset configuration module
# ABOUTME: Tests preset loading and CLI override functionality

from outline.presets import DEFAULT_PRESET, PRESETS, get_config


class TestPresetDataclass:
    """Tests for Preset dataclass."""

    def test_preset_has_all_fields(self) -> None:
        """Preset contains all required configuration fields."""
        preset = PRESETS["medium"]

        assert hasattr(preset, "canny_low")
        assert hasattr(preset, "canny_high")
        assert hasattr(preset, "blur")
        assert hasattr(preset, "despeckle")
        assert hasattr(preset, "close_gaps")
        assert hasattr(preset, "simplify")

    def test_preset_is_frozen(self) -> None:
        """Preset instances are immutable."""
        preset = PRESETS["medium"]

        try:
            preset.blur = 999  # type: ignore[misc]
            raise AssertionError("Expected FrozenInstanceError")
        except AttributeError:
            pass  # Expected


class TestPresetValues:
    """Tests for preset configuration values."""

    def test_all_presets_exist(self) -> None:
        """All documented presets are defined."""
        expected = {"photo", "artwork", "sketch", "low", "medium", "high"}
        assert set(PRESETS.keys()) == expected

    def test_photo_preset_has_high_blur(self) -> None:
        """Photo preset uses higher blur for noise reduction."""
        assert PRESETS["photo"].blur > PRESETS["artwork"].blur

    def test_high_preset_has_low_thresholds(self) -> None:
        """High detail preset uses lower Canny thresholds."""
        assert PRESETS["high"].canny_low < PRESETS["low"].canny_low
        assert PRESETS["high"].canny_high < PRESETS["low"].canny_high

    def test_artwork_preset_minimal_cleanup(self) -> None:
        """Artwork preset preserves fine detail with minimal cleanup."""
        assert PRESETS["artwork"].despeckle <= 2
        assert PRESETS["artwork"].close_gaps == 0

    def test_low_preset_aggressive_simplification(self) -> None:
        """Low detail preset uses aggressive path simplification."""
        assert PRESETS["low"].simplify > PRESETS["high"].simplify


class TestGetConfig:
    """Tests for get_config function."""

    def test_default_returns_medium_preset(self) -> None:
        """No arguments returns medium preset."""
        config = get_config()
        assert config == PRESETS[DEFAULT_PRESET]

    def test_named_preset_returns_correct_values(self) -> None:
        """Named preset returns expected configuration."""
        config = get_config("photo")
        assert config == PRESETS["photo"]

    def test_unknown_preset_falls_back_to_medium(self) -> None:
        """Unknown preset name falls back to medium."""
        config = get_config("nonexistent")
        assert config == PRESETS[DEFAULT_PRESET]

    def test_cli_override_blur(self) -> None:
        """CLI blur override takes precedence."""
        config = get_config("medium", blur=99)
        assert config.blur == 99
        # Other values unchanged
        assert config.canny_low == PRESETS["medium"].canny_low

    def test_cli_override_canny_thresholds(self) -> None:
        """CLI Canny overrides take precedence."""
        config = get_config("photo", canny_low=10, canny_high=200)
        assert config.canny_low == 10
        assert config.canny_high == 200
        # Other values from preset
        assert config.blur == PRESETS["photo"].blur

    def test_cli_override_despeckle(self) -> None:
        """CLI despeckle override takes precedence."""
        config = get_config("artwork", despeckle=50)
        assert config.despeckle == 50

    def test_cli_override_close_gaps(self) -> None:
        """CLI close_gaps override takes precedence."""
        config = get_config("sketch", close_gaps=10)
        assert config.close_gaps == 10

    def test_cli_override_simplify(self) -> None:
        """CLI simplify override takes precedence."""
        config = get_config("high", simplify=5.0)
        assert config.simplify == 5.0

    def test_multiple_overrides(self) -> None:
        """Multiple CLI overrides all take precedence."""
        config = get_config(
            "medium",
            canny_low=25,
            canny_high=75,
            blur=7,
            despeckle=15,
            close_gaps=4,
            simplify=1.5,
        )
        assert config.canny_low == 25
        assert config.canny_high == 75
        assert config.blur == 7
        assert config.despeckle == 15
        assert config.close_gaps == 4
        assert config.simplify == 1.5

    def test_none_values_not_applied(self) -> None:
        """None values don't override preset."""
        config = get_config("photo", blur=None, despeckle=None)
        assert config.blur == PRESETS["photo"].blur
        assert config.despeckle == PRESETS["photo"].despeckle

    def test_returns_new_preset_instance(self) -> None:
        """Override returns new Preset, doesn't modify original."""
        original = PRESETS["medium"]
        config = get_config("medium", blur=99)

        assert config is not original
        assert original.blur != 99
        assert config.blur == 99
