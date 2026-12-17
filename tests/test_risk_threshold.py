# Copyright (c) 2026 Freefall contributors
# SPDX-License-Identifier: MIT

"""Only finite, normalized thresholds may reach the confirmation gate."""

import tomllib

import pytest

from freefall.config import ConfigError, load_config


@pytest.fixture
def config_path(tmp_path, monkeypatch):
    monkeypatch.delenv("FREEFALL_RISK_THRESHOLD", raising=False)
    path = tmp_path / "user.toml"
    path.touch()
    return path


@pytest.mark.parametrize("source", ["toml", "env", "override"])
@pytest.mark.parametrize(
    "value",
    ["nan", "inf", "-inf", "-0.01", "1.01", "true", "1" + "0" * 400],
    ids=["nan", "inf", "neg-inf", "below", "above", "bool", "overflow"],
)
def test_bad_threshold_stops_loading(config_path, monkeypatch, source, value):
    overrides = {}
    if source == "toml":
        config_path.write_text(f"risk_threshold = {value}", encoding="utf-8")
    elif source == "env":
        monkeypatch.setenv("FREEFALL_RISK_THRESHOLD", value)
    else:
        overrides = tomllib.loads(f"risk_threshold = {value}")
    with pytest.raises(ConfigError, match="(?i)risk_threshold"):
        load_config(config_path, overrides)


@pytest.mark.parametrize("value", [0, 0.6, 1])
def test_valid_thresholds_and_precedence(config_path, monkeypatch, value):
    config_path.write_text(f"risk-threshold = {value}", encoding="utf-8")
    assert load_config(config_path).risk_threshold == value
    monkeypatch.setenv("FREEFALL_RISK_THRESHOLD", str(1 - value))
    assert load_config(config_path).risk_threshold == 1 - value
    assert load_config(config_path, {"risk_threshold": value}).risk_threshold == value


@pytest.mark.parametrize("value", ["nan", "inf", "-inf"])
def test_other_float_fields_also_require_finite_toml(config_path, value):
    config_path.write_text(f"fps = {value}", encoding="utf-8")
    with pytest.raises(ConfigError, match="fps.*finite"):
        load_config(config_path)


def test_non_finite_override_on_other_field(config_path):
    with pytest.raises(ConfigError, match="fps.*finite"):
        load_config(config_path, {"fps": float("nan")})


def test_invalid_env_stops_before_a_later_override(config_path, monkeypatch):
    monkeypatch.setenv("FREEFALL_RISK_THRESHOLD", "1.1")
    with pytest.raises(ConfigError, match="FREEFALL_RISK_THRESHOLD"):
        load_config(config_path, {"risk_threshold": 0.5})


def test_invalid_toml_stops_before_a_later_override(config_path):
    config_path.write_text("risk_threshold = 1.1", encoding="utf-8")
    with pytest.raises(ConfigError, match="risk_threshold"):
        load_config(config_path, {"risk_threshold": 0.5})


def test_untrusted_threshold_is_ignored_but_explicit_path_is_validated(tmp_path, monkeypatch):
    from freefall import config

    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("FREEFALL_RISK_THRESHOLD", raising=False)
    monkeypatch.setattr(config, "CONFIG_PATHS", [config.CWD_CONFIG])
    config.CWD_CONFIG.write_text("risk_threshold = 1.1", encoding="utf-8")
    assert load_config().risk_threshold == config.Config().risk_threshold
    with pytest.raises(ConfigError, match="risk_threshold"):
        load_config(config.CWD_CONFIG)


def test_doctor_reports_bad_threshold_before_permission_checks(config_path, monkeypatch, capsys):
    from freefall import cli

    monkeypatch.setattr(cli, "_perm_checks", lambda: pytest.fail("unexpected permission check"))
    config_path.write_text("risk_threshold = nan", encoding="utf-8")
    assert cli.main(["doctor", "--config", str(config_path)]) == 2
    assert "risk_threshold" in capsys.readouterr().err
