from app.core.config import get_settings


def test_settings_defaults():
    settings = get_settings()
    assert settings.app_name == "ai-sre-agent"
    assert settings.prom_url.startswith("http")
    assert settings.dry_run is True
