"""
Bybit Easy Earn 产品监控模块
"""
import logging
import time
import asyncio
import aiohttp
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# 币种ID映射表
COIN_MAP = {
    5: "USDT",
    858: "XAUT",
    1099: "IMU",
    1098: "ELSA",
}

@dataclass
class Product:
    """理财产品数据"""
    product_id: str
    coin: str
    apy: float  # 年化收益率 (%)
    countdown_days: float  # 剩余天数
    staking_term: int  # 锁仓期限（天）
    max_amount: str
    deposited: str
    tag: str

    def to_message(self) -> str:
        """格式化为消息"""
        return (
            f"【Bybit 高收益产品】\n"
            f"币种: {self.coin}\n"
            f"年化: {self.apy:.2f}%\n"
            f"锁仓: {self.staking_term}天\n"
            f"剩余: {self.countdown_days:.1f}天\n"
            f"额度: {self.deposited}/{self.max_amount}\n"
            f"标签: {self.tag}"
        )


class BybitMonitor:
    """Bybit Easy Earn 监控器"""

    def __init__(self, api_url: str, min_apy: float, max_countdown_days: float):
        self.api_url = api_url
        self.min_apy = min_apy
        self.max_countdown_days = max_countdown_days
        self._seen_products: set = set()
        self._session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session

    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()

    async def fetch_products(self) -> List[Dict[str, Any]]:
        """获取产品列表"""
        for retry in range(3):
            try:
                session = await self._get_session()
                headers = {
                    "content-type": "application/json",
                    "accept": "*/*",
                    "origin": "https://www.bybit.global",
                    "referer": "https://www.bybit.global/zh-MY/earn/easy-earn",
                    "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36",
                    "platform": "pc",
                    "lang": "zh-MY",
                    "guid": "f0cd6536-4332-8cb0-2e6e-2214f4f4b547",
                    "cookie": "_by_l_g_d=f0cd6536-4332-8cb0-2e6e-2214f4f4b547; deviceId=8240db05-bf45-8ee6-1bb8-151cb6f12b62",
                }
                payload = {
                    "version": 1,
                    "product_area_list": [1, 3, 4],
                    "need_fixed_loan_products": False
                }
                async with session.post(self.api_url, json=payload, headers=headers, timeout=15) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        if data.get("ret_code") == 0:
                            return data.get("result", {}).get("exclusive_products", [])
            except Exception as e:
                if retry < 2:
                    await asyncio.sleep(2)
                else:
                    logger.error(f"获取 Bybit 产品失败: {e}")
        return []

    def _parse_product(self, raw: Dict[str, Any], current_time: float) -> Optional[Product]:
        """解析产品数据"""
        try:
            apy_str = raw.get("apy", "0%").replace("%", "")
            apy = float(apy_str)
            end_time = int(raw.get("subscribe_end_at", 0))
            countdown_days = (end_time - current_time) / 86400
            coin_id = raw.get("coin", 0)
            coin_name = COIN_MAP.get(coin_id, f"COIN_{coin_id}")
            tag_info = raw.get("product_tag_info", {})

            return Product(
                product_id=raw.get("product_id", ""),
                coin=coin_name,
                apy=apy,
                countdown_days=countdown_days,
                staking_term=int(raw.get("staking_term", 0)),
                max_amount=raw.get("product_max_amount", "0"),
                deposited=raw.get("total_deposit_amount", "0"),
                tag=tag_info.get("display_tag_key", "")
            )
        except Exception as e:
            logger.error(f"解析产品失败: {e}")
            return None

    async def init_products(self):
        """初始化，预加载已有产品ID（避免首次推送历史）"""
        raw_products = await self.fetch_products()
        current_time = time.time()
        for raw in raw_products:
            product = self._parse_product(raw, current_time)
            if product and product.apy >= self.min_apy:
                self._seen_products.add(product.product_id)
        logger.info(f"已初始化 Bybit，记录 {len(self._seen_products)} 个产品")

    async def check_products(self) -> List[Product]:
        """检查符合条件的新产品"""
        raw_products = await self.fetch_products()
        current_time = time.time()
        matched = []

        for raw in raw_products:
            product = self._parse_product(raw, current_time)
            if not product:
                continue

            # 检查是否符合条件
            if product.apy >= self.min_apy and product.countdown_days <= self.max_countdown_days:
                # 检查是否已通知过
                if product.product_id not in self._seen_products:
                    self._seen_products.add(product.product_id)
                    matched.append(product)
                    logger.info(f"发现新产品: {product.coin} APY={product.apy}%")

        return matched
