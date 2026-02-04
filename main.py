"""
Twitter 和 Bybit 监控主程序
"""
import asyncio
import logging
from config import config
from qq_bot import QQBot
from bybit_monitor import BybitMonitor
from twitter_monitor import TwitterMonitor
from command_handler import CommandHandler

logging.basicConfig(
    level=getattr(logging, config.log_level),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)


class MonitorApp:
    """监控应用主类"""

    def __init__(self):
        self.qq_bot = QQBot(
            config.qq_bot.http_url,
            config.qq_bot.access_token
        )
        self.bybit = BybitMonitor(
            config.bybit.api_url,
            config.bybit.min_apy,
            config.bybit.max_countdown_days
        )
        self.twitter = TwitterMonitor(config.twitter.api_key)
        self.cmd_handler = CommandHandler()
        self.bot_qq = ""
        self._running = True
        self._setup_callbacks()

    def _setup_callbacks(self):
        """设置命令回调"""
        self.cmd_handler.set_callback("on_x_add", self._on_x_add)
        self.cmd_handler.set_callback("on_x_remove", self._on_x_remove)
        self.cmd_handler.set_callback("on_api_key_change", self._on_api_key_change)
        self.cmd_handler.set_callback("on_bybit_change", self._on_bybit_change)

    def _on_x_add(self, user: str):
        """添加 X 用户回调"""
        asyncio.create_task(self.twitter.init_user(user))

    def _on_x_remove(self, user: str):
        """移除 X 用户回调"""
        pass

    def _on_api_key_change(self, key: str):
        """修改 API Key 回调"""
        self.twitter.api_key = key

    def _on_bybit_change(self, apy: float, days: float):
        """修改 Bybit 参数回调"""
        self.bybit.min_apy = apy
        self.bybit.max_countdown_days = days

    async def _get_bybit_info(self) -> str:
        """获取所有 Bybit 理财产品信息"""
        try:
            raw_products = await self.bybit.fetch_products()
            if not raw_products:
                return "获取 Bybit 产品失败"

            import time
            current_time = time.time()
            lines = ["【Bybit 理财产品】"]

            for raw in raw_products:
                product = self.bybit._parse_product(raw, current_time)
                if product:
                    lines.append(
                        f"{product.coin}: APY={product.apy}% "
                        f"锁{product.staking_term}天 "
                        f"剩{product.countdown_days:.1f}天"
                    )

            return "\n".join(lines) if len(lines) > 1 else "暂无产品"
        except Exception as e:
            return f"查询失败: {e}"

    async def _bybit_loop(self):
        """Bybit 监控循环"""
        while self._running:
            try:
                products = await self.bybit.check_products()
                for p in products:
                    msg = p.to_message()
                    await self.qq_bot.broadcast(
                        config.qq_bot.target_groups, msg
                    )
            except Exception as e:
                logger.error(f"Bybit 监控异常: {e}")
            await asyncio.sleep(config.bybit.poll_interval)

    async def _twitter_loop(self):
        """X 监控循环"""
        while self._running:
            try:
                for user in self.cmd_handler.x_users:
                    new_tweets = await self.twitter.check_new_tweets(user)
                    for tweet in new_tweets:
                        msg = self.twitter.format_tweet(tweet)
                        await self.qq_bot.broadcast(
                            config.qq_bot.target_groups, msg
                        )
            except Exception as e:
                logger.error(f"X 监控异常: {e}")
            await asyncio.sleep(config.twitter.poll_interval)

    async def init_monitors(self):
        """初始化监控，从持久化配置加载"""
        # 初始化 X 监控用户
        for user in self.cmd_handler.x_users:
            await self.twitter.init_user(user)
        # 设置 API Key
        if self.cmd_handler.x_api_key:
            self.twitter.api_key = self.cmd_handler.x_api_key
        # 设置 Bybit 参数
        self.bybit.min_apy = self.cmd_handler.bybit_min_apy
        self.bybit.max_countdown_days = self.cmd_handler.bybit_max_days
        logger.info(f"已加载配置: X用户={len(self.cmd_handler.x_users)}, Bybit APY>={self.cmd_handler.bybit_min_apy}%")

    async def _command_loop(self):
        """命令轮询循环"""
        seen_msg_ids: set = set()

        # 预加载历史消息ID，避免处理旧消息
        for group_id in config.qq_bot.target_groups:
            try:
                messages = await self.qq_bot.get_group_msg_history(group_id, 20)
                for msg in messages:
                    msg_id = msg.get("message_id")
                    if msg_id:
                        seen_msg_ids.add(msg_id)
                logger.info(f"已预加载群 {group_id} 的 {len(messages)} 条历史消息")
            except Exception as e:
                logger.error(f"预加载消息失败: {e}")

        while self._running:
            try:
                for group_id in config.qq_bot.target_groups:
                    messages = await self.qq_bot.get_group_msg_history(group_id, 10)
                    for msg in messages:
                        msg_id = msg.get("message_id")
                        if msg_id and msg_id not in seen_msg_ids:
                            seen_msg_ids.add(msg_id)
                            await self.handle_message(msg, group_id)
                    # 限制缓存大小
                    if len(seen_msg_ids) > 1000:
                        seen_msg_ids = set(list(seen_msg_ids)[-500:])
            except Exception as e:
                logger.error(f"命令轮询异常: {e}")
            await asyncio.sleep(3)

    async def handle_message(self, data: dict, group_id: int):
        """处理收到的群消息"""
        message = data.get("raw_message", "") or data.get("message", "")
        if not message:
            return
        cmd = self.cmd_handler.parse_command(str(message), self.bot_qq)
        if cmd:
            # 特殊处理异步命令
            if cmd["action"] == "query_bybit":
                reply = await self._get_bybit_info()
            else:
                reply = self.cmd_handler.execute(cmd)
            await self.qq_bot.send_group_msg(group_id, reply)

    async def run(self):
        """运行监控"""
        logger.info("启动监控服务...")

        # 获取机器人QQ号
        login_info = await self.qq_bot.get_login_info()
        if login_info:
            self.bot_qq = str(login_info.get("user_id", ""))
            logger.info(f"机器人QQ: {self.bot_qq}")

        await self.init_monitors()
        await self.bybit.init_products()

        tasks = [
            asyncio.create_task(self._bybit_loop()),
            asyncio.create_task(self._twitter_loop()),
            asyncio.create_task(self._command_loop())
        ]

        try:
            await asyncio.gather(*tasks)
        finally:
            await self.cleanup()

    async def cleanup(self):
        """清理资源"""
        self._running = False
        await self.qq_bot.close()
        await self.bybit.close()
        await self.twitter.close()
        logger.info("监控服务已停止")


def main():
    app = MonitorApp()
    try:
        asyncio.run(app.run())
    except KeyboardInterrupt:
        logger.info("收到退出信号")


if __name__ == "__main__":
    main()
