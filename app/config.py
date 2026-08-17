from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    broker_brain_api_key: str = Field(default="", validation_alias="BROKER_BRAIN_API_KEY")
    broker_brain_host: str = Field(default="127.0.0.1", validation_alias="BROKER_BRAIN_HOST")
    broker_brain_port: int = Field(default=8788, validation_alias="BROKER_BRAIN_PORT")

    individual_app_api_base: str = Field(
        default="http://boa.runasp.net/admin/IndividualAppApi.asp",
        validation_alias="INDIVIDUAL_APP_API_BASE",
    )
    individual_app_api_key: str = Field(default="", validation_alias="INDIVIDUAL_APP_API_KEY")

    llm_provider: str = Field(default="stub", validation_alias="LLM_PROVIDER")
    openai_api_key: str = Field(default="", validation_alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4o-mini", validation_alias="OPENAI_MODEL")

    broker_country: str = Field(default="US", validation_alias="BROKER_COUNTRY")
    broker_locale: str = Field(default="en", validation_alias="BROKER_LOCALE")
    guardrails_enabled: bool = Field(default=False, validation_alias="GUARDRAILS_ENABLED")

    sales_join_url: str = Field(default="https://www.bartervegas.com", validation_alias="SALES_JOIN_URL")
    sales_group_name: str = Field(default="our barter group", validation_alias="SALES_GROUP_NAME")

    knowledge_admin_password: str = Field(default="", validation_alias="KNOWLEDGE_ADMIN_PASSWORD")
    session_secret: str = Field(default="change-me-broker-brain-session", validation_alias="SESSION_SECRET")

    @property
    def knowledge_ui_enabled(self) -> bool:
        return bool(self.knowledge_admin_password.strip())

    @property
    def data_dir(self) -> Path:
        return BASE_DIR / "data"

    @property
    def llm_enabled(self) -> bool:
        return self.llm_provider.strip().lower() == "openai" and bool(self.openai_api_key.strip())

    @property
    def guardrails_config_dir(self) -> Path:
        return BASE_DIR / "guardrails_config"


@lru_cache
def get_settings() -> Settings:
    return Settings()
