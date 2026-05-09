from pydantic import Field, ConfigDict
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
	model_config = SettingsConfigDict(
		env_file=".env",
		env_file_encoding="utf-8",
		extra="ignore"
	)

	db_host: str = Field(default="db", alias="DB_HOST")
	db_user: str = Field(default="root", alias="MYSQL_USER")
	db_password: str = Field(default="", alias="MYSQL_PASSWORD")
	db_name: str = Field(default="wig20", alias="MYSQL_DATABASE")

	mcp_server_url: str = Field(default="http://mcp:8001/sse", alias="MCP_SERVER_URL")
	ollama_url: str = Field(default="http://ollama:11434/api/generate", alias="OLLAMA_URL")
	ollama_model: str = Field(default="qwen2.5:3b", alias="OLLAMA_MODEL")
	api_url: str = Field(default="http://localhost:8000/ask", alias="API_URL")


settings = Settings()

# Module-level constants for backwards compatibility
DB_HOST = settings.db_host
DB_USER = settings.db_user
DB_PASSWORD = settings.db_password
DB_NAME = settings.db_name
