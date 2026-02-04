"""
Twitter 监控模块 - 智能轮询方案
只在有新推文时通知，本地记录已处理的推文ID
"""
import logging
import asyncio
import aiohttp
from typing import List, Dict, Set, Optional

logger = logging.getLogger(__name__)

class TwitterMonitor:
    """Twitter 监控器 - 轮询方案"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.twitterapi.io"
        self._seen_ids: Set[str] = set()  # 已处理的推文ID
        self._session: Optional[aiohttp.ClientSession] = None

    def _headers(self) -> Dict[str, str]:
        return {
            "X-API-Key": self.api_key,
            "Accept-Encoding": "gzip, deflate",
        }

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(headers=self._headers())
        return self._session

    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()

    async def get_user_tweets(self, username: str) -> List[Dict]:
        """获取用户最新推文（排除回复）"""
        session = await self._get_session()
        url = f"{self.base_url}/twitter/user/last_tweets?userName={username}"
        try:
            async with session.get(url) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    tweets = data.get("data", {}).get("tweets", [])
                    # 只返回原创推文，排除回复
                    return [t for t in tweets if not t.get("isReply")]
        except Exception as e:
            logger.error(f"获取 {username} 推文失败: {e}")
        return []

    async def check_new_tweets(self, username: str) -> List[Dict]:
        """检查新推文，只返回未处理过的"""
        tweets = await self.get_user_tweets(username)
        new_tweets = []
        for t in tweets:
            tid = t.get("id")
            if tid and tid not in self._seen_ids:
                self._seen_ids.add(tid)
                new_tweets.append(t)
        if new_tweets:
            logger.info(f"@{username} 有 {len(new_tweets)} 条新推文")
        return new_tweets

    async def init_user(self, username: str):
        """初始化用户，预加载已有推文ID（避免首次推送历史）"""
        tweets = await self.get_user_tweets(username)
        for t in tweets:
            tid = t.get("id")
            if tid:
                self._seen_ids.add(tid)
        logger.info(f"已初始化 @{username}，记录 {len(tweets)} 条历史推文")

    @staticmethod
    def format_tweet(tweet: Dict) -> str:
        """格式化推文为消息"""
        author = tweet.get("author", {})
        return (
            f"【Twitter 新推文】\n"
            f"@{author.get('userName', '未知')}\n"
            f"{tweet.get('text', '')}\n"
            f"{tweet.get('url', '')}"
        )
