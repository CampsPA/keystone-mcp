from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # App
    app_name: str = "fastapi-mcp"
    # true -> is stateless (tools and resources only, scales easily but logging, profess, and sampling don't reach the client)
    # false -> is stateful (those work, but scaling to several servers ir harder)
    mcp_stateless : bool = True # setting this to true is the default

    # Hosts allowed to call the /mcp, comma separated; on Raiway we add the domain
    mcp_allowed_hosts : str = "127.0.0.1:*,localhost:*" 

    # Quickbooks
    qb_client_id : str 
    qb_client_secret : str 
    qb_realm_id : str 
    qb_refresh_token : str 
    qb_base_url : str = "https://sandbox-quickbooks.api.intuit.com"
    qb_token_url : str = "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer"
    qb_token_file : str = ".qb_tokens.json"
    # Database
    database_hostname : str
    database_port : str
    database_username : str
    database_password : str
    database_name : str

    model_config = SettingsConfigDict(env_file = ".env", extra="ignore")

settings = Settings() # settings holds every value in .env that matches a field in the Settings class (and the defaults for the rest).
# Any file can use these values by importing settings, then accessing settings.value