from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_name: str = 'TenantFlow API'
    api_version: str = 'v1'
    database_url: str = 'sqlite:///./tenantflow.db'
    redis_url: str = 'redis://localhost:6379/0'
    cors_origins: str = 'http://localhost:3000'
    jwt_secret: str = 'change-me'
    jwt_algorithm: str = 'HS256'
    jwt_expire_minutes: int = 60 * 24 * 7
    internal_token: str = 'dev-internal-token'
    demo_org_slug: str = 'acme-studio'
    demo_owner_email: str = 'owner@acme-studio.dev'


settings = Settings()
