import pytest

from logolith import i18n


@pytest.fixture(autouse=True)
def english_without_settings(monkeypatch, tmp_path_factory):
    """Tests never see the language or the settings of whoever runs them."""
    for name in (i18n.OVERRIDE_VARIABLE, *i18n.LOCALE_VARIABLES):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path_factory.mktemp("config")))
    i18n.set_language(None)
    yield
    i18n.set_language(None)
