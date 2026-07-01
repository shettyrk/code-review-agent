from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    backend_url: str = Field("http://localhost:8080", alias="AI_REVIEW_BACKEND_URL")
    internal_token: str = Field("", alias="AI_REVIEW_INTERNAL_TOKEN")
    redis_url: str = Field("redis://localhost:6379/0", alias="AI_REVIEW_REDIS_URL")
    queue_name: str = Field("review-jobs", alias="AI_REVIEW_QUEUE_NAME")
    worker_enabled: bool = Field(True, alias="AI_REVIEW_WORKER_ENABLED")

    llm_provider: str = Field("auto", alias="AI_REVIEW_LLM_PROVIDER")
    openai_api_key: str | None = Field(None, alias="OPENAI_API_KEY")
    openai_model: str = Field("gpt-4o", alias="OPENAI_MODEL")
    llm_max_output_tokens: int = Field(1800, alias="AI_REVIEW_LLM_MAX_OUTPUT_TOKENS")
    llm_input_char_limit: int = Field(12000, alias="AI_REVIEW_LLM_INPUT_CHARS")

    ollama_base_url: str = Field("http://localhost:11434", alias="OLLAMA_BASE_URL")
    ollama_model: str = Field("llama3.2:latest", alias="OLLAMA_MODEL")
    ollama_timeout_seconds: float = Field(120.0, alias="OLLAMA_TIMEOUT_SECONDS")

    max_deep_files: int = Field(30, alias="AI_REVIEW_MAX_DEEP_FILES")
    max_hunks_per_file: int = Field(20, alias="AI_REVIEW_MAX_HUNKS_PER_FILE")
    enable_test_gen: bool = Field(True, alias="AI_REVIEW_ENABLE_TEST_GEN")

    checkstyle_config: str | None = Field(None, alias="CHECKSTYLE_CONFIG")


@lru_cache
def get_settings() -> Settings:
    return Settings()
