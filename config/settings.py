import os
from typing import List
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """アプリケーション設定"""

    # Document Intelligence
    docintel_endpoint: str = os.getenv("DOCINTEL_ENDPOINT", "")
    docintel_key: str = os.getenv("DOCINTEL_KEY", "")
    docintel_enabled: bool = os.getenv("DOCINTEL_ENABLED", "true").lower() == "true"
    docintel_file_types: List[str] = [".pdf", ".tif", ".tiff", ".png", ".jpg", ".jpeg"]
    docintel_api_version: str = os.getenv("DOCINTEL_API_VERSION", "2024-07-31-preview")

    # Azure Storage
    azure_storage_connection_string: str = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "")

    # ローカル用デフォルト
    local_default_input_dir: str = os.getenv("LOCAL_DEFAULT_INPUT_DIR", "./docs")
    local_default_output_dir: str = os.getenv("LOCAL_DEFAULT_OUTPUT_DIR", "./docs_md")

    @classmethod
    def validate(cls, require_docintel: bool = True) -> bool:
        """必須設定の検証"""
        if require_docintel and cls.docintel_enabled:
            if not cls.docintel_endpoint:
                raise ValueError("DOCINTEL_ENDPOINT が設定されていません")
            if not cls.docintel_key:
                raise ValueError("DOCINTEL_KEY が設定されていません")
        return True


settings = Settings()
