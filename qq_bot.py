"""
QQ 机器人消息发送模块 (OneBot 标准)
"""
import logging
import asyncio
import aiohttp
from typing import List, Optional, Callable, Dict, Any

logger = logging.getLogger(__name__)

class QQBot:
    """OneBot 标准的 QQ 机器人客户端"""

    def __init__(self, http_url: str, access_token: str = ""):
        self.http_url = http_url.rstrip("/")
        self.access_token = access_token
        self._session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            headers = {}
            if self.access_token:
                headers["Authorization"] = f"Bearer {self.access_token}"
            self._session = aiohttp.ClientSession(headers=headers)
        return self._session

    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()

    async def send_group_msg(self, group_id: int, message: str) -> bool:
        """发送群消息"""
        try:
            session = await self._get_session()
            url = f"{self.http_url}/send_group_msg"
            payload = {
                "group_id": group_id,
                "message": message
            }
            async with session.post(url, json=payload) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get("status") == "ok":
                        logger.info(f"消息已发送到群 {group_id}")
                        return True
                    logger.error(f"发送失败: {data}")
                else:
                    logger.error(f"HTTP 错误: {resp.status}")
        except Exception as e:
            logger.error(f"发送群消息异常: {e}")
        return False

    async def broadcast(self, group_ids: List[int], message: str):
        """广播消息到多个群"""
        for gid in group_ids:
            await self.send_group_msg(gid, message)
            await asyncio.sleep(0.5)  # 避免请求过快

    async def get_login_info(self) -> Optional[Dict[str, Any]]:
        """获取机器人登录信息"""
        try:
            session = await self._get_session()
            url = f"{self.http_url}/get_login_info"
            async with session.get(url) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get("status") == "ok":
                        return data.get("data", {})
        except Exception as e:
            logger.error(f"获取登录信息失败: {e}")
        return None

    async def get_group_msg_history(self, group_id: int, count: int = 20) -> List[Dict]:
        """获取群消息历史"""
        for retry in range(3):
            try:
                session = await self._get_session()
                url = f"{self.http_url}/get_group_msg_history"
                payload = {"group_id": group_id, "count": count}
                async with session.post(url, json=payload, timeout=10) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        if data.get("status") == "ok":
                            return data.get("data", {}).get("messages", [])
            except Exception as e:
                if retry < 2:
                    await asyncio.sleep(1)
                else:
                    logger.error(f"获取群消息历史失败: {e}")
        return []
