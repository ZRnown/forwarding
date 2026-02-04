"""
配置加载模块 - 从 YAML 文件读取配置
"""
import yaml
from pathlib import Path
from dataclasses import dataclass
from typing import List

CONFIG_PATH = Path(__file__).parent / "config.yaml"


def load_config() -> dict:
    """加载配置文件"""
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


@dataclass
class QQBotConfig:
    http_url: str
    ws_url: str
    access_token: str
    target_groups: List[int]


@dataclass
class TwitterConfig:
    api_key: str
    monitor_users: List[str]
    poll_interval: int = 300


@dataclass
class BybitConfig:
    api_url: str
    min_apy: float
    max_countdown_days: float
    poll_interval: int


@dataclass
class Config:
    qq_bot: QQBotConfig
    twitter: TwitterConfig
    bybit: BybitConfig
    log_level: str


def build_config() -> Config:
    """构建配置对象"""
    _config = load_config()

    qq = _config.get("qq_bot", {})
    tw = _config.get("twitter", {})
    bb = _config.get("bybit", {})

    return Config(
        qq_bot=QQBotConfig(
            http_url=qq.get("http_url", "http://127.0.0.1:3000"),
            ws_url=qq.get("ws_url", "ws://127.0.0.1:3001"),
            access_token=qq.get("access_token", ""),
            target_groups=qq.get("target_groups", []),
        ),
        twitter=TwitterConfig(
            api_key=tw.get("api_key", ""),
            monitor_users=tw.get("monitor_users", []),
            poll_interval=tw.get("poll_interval", 300),
        ),
        bybit=BybitConfig(
            api_url="https://www.bybit.global/x-api/s1/byfi/get-easy-earn-operation-area-product-cards",
            min_apy=bb.get("min_apy", 100.0),
            max_countdown_days=bb.get("max_countdown_days", 60.0),
            poll_interval=bb.get("poll_interval", 300),
        ),
        log_level=_config.get("log_level", "INFO"),
    )


config = build_config()
