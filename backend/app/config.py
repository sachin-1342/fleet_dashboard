from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # SQLite for instant local start. Swap to Postgres later:
    # DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/rhea
    database_url: str = "sqlite:///./rhea.db"
    llm_provider: str = "gemini"       # gemini | mistral — the multi-AI switch
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    mistral_api_key: str = ""
    mistral_model: str = "mistral-small-latest"
    embed_provider: str = "gemini"     # embeddings stay on gemini free tier for pilot
    embed_model: str = "gemini-embedding-001"
    embed_dim: int = 768
    class Config:
        env_file = ".env"

settings = Settings()
