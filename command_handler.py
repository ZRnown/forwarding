"""
QQ 命令处理模块
支持通过 @机器人 来控制监控参数
"""
import re
import logging
from typing import Optional, Callable, Dict, Any
from storage import load_data, save_data

logger = logging.getLogger(__name__)


class CommandHandler:
    """命令处理器"""

    def __init__(self):
        self._callbacks: Dict[str, Callable] = {}
        self._load()

    def _load(self):
        """从文件加载配置"""
        data = load_data()
        self.x_users: set = set(data.get("x_users", []))
        self.x_api_key: str = data.get("x_api_key", "")
        self.bybit_min_apy: float = data.get("bybit_min_apy", 100.0)
        self.bybit_max_days: float = data.get("bybit_max_days", 60.0)

    def _save(self):
        """保存配置到文件"""
        data = {
            "x_users": list(self.x_users),
            "x_api_key": self.x_api_key,
            "bybit_min_apy": self.bybit_min_apy,
            "bybit_max_days": self.bybit_max_days,
        }
        save_data(data)

    def set_callback(self, name: str, callback: Callable):
        """设置回调函数"""
        self._callbacks[name] = callback

    def parse_command(self, message: str, bot_qq: str) -> Optional[Dict[str, Any]]:
        """
        解析命令消息
        返回: {"action": "xxx", "params": {...}} 或 None
        """
        # 检查是否 @机器人
        at_pattern = rf"\[CQ:at,qq={bot_qq}\]|@{bot_qq}"
        if not re.search(at_pattern, message):
            return None

        # 移除 @ 部分，获取纯命令
        cmd = re.sub(at_pattern, "", message).strip()

        # 帮助命令
        if cmd in ["帮助", "help", "?"]:
            return {"action": "help", "params": {}}

        # 查看状态
        if cmd in ["状态", "status"]:
            return {"action": "status", "params": {}}

        # 添加 X 用户: 添加监控 @elonmusk
        match = re.match(r"添加监控\s*@?(\w+)", cmd)
        if match:
            return {"action": "add_x", "params": {"user": match.group(1)}}

        # 删除 X 用户: 删除监控 @elonmusk
        match = re.match(r"删除监控\s*@?(\w+)", cmd)
        if match:
            return {"action": "remove_x", "params": {"user": match.group(1)}}

        # 设置 API Key: 设置key xxx
        match = re.match(r"设置key\s+(\S+)", cmd, re.IGNORECASE)
        if match:
            return {"action": "set_api_key", "params": {"key": match.group(1)}}

        # 设置 Bybit: 设置bybit 150 30
        match = re.match(r"设置bybit\s+(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)", cmd, re.IGNORECASE)
        if match:
            return {"action": "set_bybit", "params": {"apy": float(match.group(1)), "days": float(match.group(2))}}

        # 列出监控用户
        if cmd in ["监控列表", "列表", "list"]:
            return {"action": "list_x", "params": {}}

        # 查询 Bybit 理财产品
        if cmd.lower() == "bybit":
            return {"action": "query_bybit", "params": {}}

        return None

    def execute(self, cmd: Dict[str, Any]) -> str:
        """执行命令并返回结果消息"""
        action = cmd["action"]
        params = cmd["params"]

        if action == "help":
            return self._help()
        elif action == "status":
            return self._status()
        elif action == "add_x":
            return self._add_x(params["user"])
        elif action == "remove_x":
            return self._remove_x(params["user"])
        elif action == "set_api_key":
            return self._set_api_key(params["key"])
        elif action == "set_bybit":
            return self._set_bybit(params["apy"], params["days"])
        elif action == "list_x":
            return self._list_x()
        elif action == "query_bybit":
            return self._query_bybit()

        return "未知命令"

    def _help(self) -> str:
        return (
            "【监控机器人命令】\n"
            "状态 - 查看当前配置\n"
            "监控列表 - 查看X监控用户\n"
            "添加监控 用户名 - 添加X监控\n"
            "删除监控 用户名 - 删除X监控\n"
            "设置key API密钥 - 设置X API Key\n"
            "设置bybit APY 天数 - 设置Bybit参数\n"
            "bybit - 查询所有理财产品"
        )

    def _status(self) -> str:
        users = ", ".join(f"@{u}" for u in self.x_users) or "无"
        key_status = "已设置" if self.x_api_key else "未设置"
        return (
            f"【当前状态】\n"
            f"X监控用户: {users}\n"
            f"X API Key: {key_status}\n"
            f"Bybit最小APY: {self.bybit_min_apy}%\n"
            f"Bybit最大天数: {self.bybit_max_days}天"
        )

    def _add_x(self, user: str) -> str:
        if user in self.x_users:
            return f"@{user} 已在监控列表中"
        self.x_users.add(user)
        self._save()
        if "on_x_add" in self._callbacks:
            self._callbacks["on_x_add"](user)
        return f"已添加 @{user} 到监控列表"

    def _remove_x(self, user: str) -> str:
        if user not in self.x_users:
            return f"@{user} 不在监控列表中"
        self.x_users.remove(user)
        self._save()
        if "on_x_remove" in self._callbacks:
            self._callbacks["on_x_remove"](user)
        return f"已从监控列表移除 @{user}"

    def _set_api_key(self, key: str) -> str:
        self.x_api_key = key
        self._save()
        if "on_api_key_change" in self._callbacks:
            self._callbacks["on_api_key_change"](key)
        return f"X API Key 已更新"

    def _set_bybit(self, apy: float, days: float) -> str:
        self.bybit_min_apy = apy
        self.bybit_max_days = days
        self._save()
        if "on_bybit_change" in self._callbacks:
            self._callbacks["on_bybit_change"](apy, days)
        return f"Bybit参数已设置: 最小APY={apy}%, 最大天数={days}天"

    def _list_x(self) -> str:
        if not self.x_users:
            return "监控列表为空"
        users = "\n".join(f"  @{u}" for u in sorted(self.x_users))
        return f"【X监控列表】\n{users}"

    def _query_bybit(self) -> str:
        """查询 Bybit 理财产品（通过回调）"""
        if "on_query_bybit" in self._callbacks:
            return self._callbacks["on_query_bybit"]()
        return "Bybit 查询功能未就绪"
