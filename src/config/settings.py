"""Configuration management for SnapQuery application."""
import json
import os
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
            # Get project root (assuming this is in src/config/)
            project_root = Path(__file__).parent.parent.parent
            config_path = project_root / "config" / "config.json"
        
        self.config_path = Path(config_path)
        self._ensure_config_exists()
        self._config = self._load_config()
    
    def _ensure_config_exists(self):
        """Create config file with defaults if it doesn't exist."""
        if not self.config_path.exists():
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            default_config = {
                "api_provider": "openai",
                "api_key": "",
                "model": "gpt-4-vision-preview",
                "max_tokens": 1000,
                "temperature": 0.7,
                "screenshot_quality": 0.85
            }
            self._save_config(default_config)
    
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
            "screenshot_quality": 0.85
        }
    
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
        """Get API key."""
        return self.get("api_key", "")
    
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

