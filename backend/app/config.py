from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_mode: str = "local"

    # Chatbot / IA
    # rules|mock: motor gratuito interno, sin API externa.
    # external: proveedor primario y fallback configurables.
    llm_provider: str = "rules"
    llm_timeout_seconds: float = 8.0
    llm_max_retries: int = 2
    llm_retry_backoff_seconds: float = 1.0
    llm_final_fallback: str = "rules"
    llm_confidence_threshold: float = 0.55
    llm_circuit_failure_threshold: int = 5
    llm_circuit_reset_seconds: int = 60
    llm_force_json_mode: bool = False

    # Proveedor primario. Estilos admitidos:
    # openai_compatible | anthropic | gemini | ollama | custom_json
    llm_primary_name: str = "primary"
    llm_primary_style: str = "openai_compatible"
    llm_primary_base_url: str = ""
    llm_primary_endpoint: str = ""
    llm_primary_api_key: str = ""
    llm_primary_model: str = ""
    llm_primary_auth_header: str = "Authorization"
    llm_primary_auth_prefix: str = "Bearer"
    llm_primary_headers_json: str = "{}"
    llm_primary_request_template_json: str = ""
    llm_primary_response_path: str = ""

    # Proveedor secundario opcional. Si no tiene endpoint/modelo, se omite.
    llm_fallback_name: str = "secondary"
    llm_fallback_style: str = ""
    llm_fallback_base_url: str = ""
    llm_fallback_endpoint: str = ""
    llm_fallback_api_key: str = ""
    llm_fallback_model: str = ""
    llm_fallback_auth_header: str = "Authorization"
    llm_fallback_auth_prefix: str = "Bearer"
    llm_fallback_headers_json: str = "{}"
    llm_fallback_request_template_json: str = ""
    llm_fallback_response_path: str = ""

    # Opciones específicas de proveedores nativos.
    llm_anthropic_version: str = "2023-06-01"
    ollama_base_url: str = "http://ollama:11434"
    ollama_model: str = "qwen2.5:1.5b"

    database_url: str = "sqlite:///./packia.db"
    jwt_secret: str = "dev_secret_change_me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 12
    osrm_base_url: str = "https://router.project-osrm.org"
    frontend_url: str = "http://localhost:3000"
    backend_url: str = "http://localhost:8000"
    chat_rate_limit_per_minute: int = 30
    enable_human_review: bool = True
    max_package_weight_kg: float = 25.0
    max_delivery_attempts: int = 3
    cors_allow_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
