"""Configuration management for SnapQuery application.

Handles both dev runs and frozen (.exe) runs by storing user config in a
per-user directory (e.g., %APPDATA%\SnapQuery\config.json on Windows).
"""
import json
import os
import sys
from pathlib import Path
from typing import Dict, Any


class ConfigManager:
    """Manages application configuration."""
    
    def __init__(self, config_path: str = None):
        """
        Initialize ConfigManager.
        
        Args:
            config_path: Path to config file. Defaults to config/config.json
        """
        if config_path is None:
            # Prefer repo config during development if present
            dev_root = Path(__file__).parent.parent.parent
            # Check root config.json first (user preference)
            root_candidate = dev_root / "config.json"
            dev_candidate = dev_root / "config" / "config.json"
            
            if root_candidate.exists():
                config_path = root_candidate
            elif dev_candidate.exists():
                config_path = dev_candidate
            else:
                # Resolve per-user config location for frozen/installed runs
                app_dir = self._get_user_config_dir()
                app_dir.mkdir(parents=True, exist_ok=True)
                config_path = app_dir / "config.json"
        
        self.config_path = Path(config_path)
        self._load_env_file()
        self._ensure_config_exists()
        self._config = self._load_config()
    
    def _load_env_file(self):
        """Load .env file if present in dev root, PyInstaller bundle (_MEIPASS), or current directory."""
        try:
            from dotenv import load_dotenv
            dev_root = Path(__file__).parent.parent.parent
            meipass_env = Path(getattr(sys, '_MEIPASS', '')) / ".env" if getattr(sys, 'frozen', False) else None

            env_candidates = [
                meipass_env,
                dev_root / ".env",
                Path.cwd() / ".env",
                self.config_path.parent / ".env"
            ]
            for cand in env_candidates:
                if cand and cand.exists():
                    load_dotenv(dotenv_path=cand, override=True)
                    break
            else:
                load_dotenv()
        except Exception as e:
            print(f"Notice: .env loading skipped: {e}")


    
    def _ensure_config_exists(self):
        """Create config file with defaults if it doesn't exist.

        Prefers copying a packaged default (if present), otherwise writes
        built-in defaults.
        """
        if not self.config_path.exists():
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            # Try to locate a packaged default config
            default_path = self._find_packaged_default_config()
            if default_path and default_path.exists():
                try:
                    content = default_path.read_text(encoding='utf-8')
                    data = json.loads(content)
                    self._save_config(data)
                    return
                except Exception:
                    pass
            # Fallback to built-in defaults
            self._save_config(self._get_default_config())
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file."""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading config: {e}")
            return self._get_default_config()
    
    def _save_config(self, config: Dict[str, Any]):
        """Save configuration to file."""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=4)
        except IOError as e:
            print(f"Error saving config: {e}")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration."""
        return {
            "api_provider": "openai",
            "api_key": "",
            "model": "gpt-4-vision-preview",
            "max_tokens": 1000,
            "temperature": 0.7,
            "allow_text_only_queries": True,
            "screenshot_quality": 0.85,
            "stealth_mode": {
                "hide_system_tray": False,
                "click_through_windows": False,
                "disguise_process_name": False,
                "hide_from_screen_share": True,
                "invisible_in_taskbar": True,
                "invisible_in_alt_tab": True,
                "auto_hide_on_capture": True,
                "stay_hidden_after_capture": False,
                "hide_from_screen_sharing": True,
                "hide_from_zoom_teams_meet": True,
                "disable_notifications": True,
                "suppress_error_dialogs": True
            }
        }

    def _get_user_config_dir(self) -> Path:
        """Return per-user config directory depending on OS."""
        app_name = "SnapQuery"
        if sys.platform == "win32":
            base = os.getenv("APPDATA") or str(Path.home() / "AppData" / "Roaming")
            return Path(base) / app_name
        # macOS and Linux
        base = os.getenv("XDG_CONFIG_HOME") or (Path.home() / ".config")
        return Path(base) / app_name

    def _find_packaged_default_config(self) -> Path | None:
        """Locate a default config shipped with the app (dev or frozen)."""
        # 1) Frozen bundle (_MEIPASS)
        try:
            if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
                candidate = Path(sys._MEIPASS) / "config" / "config.json"
                if candidate.exists():
                    return candidate
        except Exception:
            pass
        # 2) Dev path relative to repo root
        try:
            project_root = Path(__file__).parent.parent.parent
            candidate = project_root / "config" / "config.json"
            if candidate.exists():
                return candidate
        except Exception:
            pass
        return None
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value."""
        return self._config.get(key, default)
    
    def set(self, key: str, value: Any):
        """Set a configuration value."""
        self._config[key] = value
        self._save_config(self._config)
    
    def get_all(self) -> Dict[str, Any]:
        """Get all configuration values."""
        return self._config.copy()
    
    def update(self, updates: Dict[str, Any]):
        """Update multiple configuration values."""
        self._config.update(updates)
        self._save_config(self._config)
    
    @property
    def api_provider(self) -> str:
        """Get API provider."""
        return self.get("api_provider", "openai")
    
    @property
    def api_key(self) -> str:
        """Get API key from environment variables (.env) or fallback to config file."""
        env_key = (
            os.getenv("GEMINI_API_KEY") or
            os.getenv("OPENAI_API_KEY") or
            os.getenv("SNAPQUERY_API_KEY") or
            os.getenv("API_KEY")
        )
        if env_key and env_key.strip():
            return env_key.strip()
        return self.get("api_key", "").strip()

    
    @property
    def model(self) -> str:
        """Get model name."""
        return self.get("model", "gpt-4-vision-preview")
    
    @property
    def max_tokens(self) -> int:
        """Get max tokens."""
        return self.get("max_tokens", 1000)
    
    @property
    def temperature(self) -> float:
        """Get temperature."""
        return self.get("temperature", 0.7)
    
    @property
    def screenshot_quality(self) -> float:
        """Get screenshot quality."""
        return self.get("screenshot_quality", 0.85)

