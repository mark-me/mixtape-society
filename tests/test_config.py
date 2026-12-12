"""A configuration with its own data folder keeps everything the app writes in that folder."""

from pathlib import Path

import pytest

from config import BaseConfig, DevelopmentConfig, ProductionConfig, TestConfig

DERIVED = ("DB_PATH", "MIXTAPE_DIR", "COVER_DIR", "AUDIO_CACHE_DIR")


def test_the_test_configuration_writes_only_in_its_own_data_folder():
    for name in DERIVED:
        assert Path(getattr(TestConfig, name)).is_relative_to(TestConfig.DATA_ROOT), name


@pytest.mark.parametrize("config", [BaseConfig, DevelopmentConfig, ProductionConfig])
def test_the_other_configurations_work_out_their_paths_from_the_data_root(config):
    assert config.DB_PATH == config.DATA_ROOT / "collection.db"
    assert config.MIXTAPE_DIR == config.DATA_ROOT / "mixtapes"
    assert config.COVER_DIR == config.DATA_ROOT / "mixtapes" / "covers"
    assert config.AUDIO_CACHE_DIR == config.DATA_ROOT / "cache" / "audio"
