"""
Bybit API 测试
运行: python test_bybit.py
"""
import asyncio
import aiohttp
import time

# Bybit API 地址
API_URL = "https://www.bybit.global/x-api/s1/byfi/get-easy-earn-operation-area-product-cards"

# 过滤条件 (可调整测试)
MIN_APY = 100.0  # 最小年化 %
MAX_COUNTDOWN_DAYS = 60.0  # 最大倒计时天数

# 币种映射
COIN_MAP = {5: "USDT", 858: "XAUT", 1099: "IMU", 1098: "ELSA"}


async def fetch_products():
    """获取产品列表"""
    headers = {
        "content-type": "application/json",
        "origin": "https://www.bybit.global",
        "referer": "https://www.bybit.global/zh-MY/earn/easy-earn",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36",
        "accept": "*/*",
    }
    payload = {
        "version": 1,
        "product_area_list": [1, 3, 4],
        "need_fixed_loan_products": False
    }
    async with aiohttp.ClientSession() as session:
        async with session.post(API_URL, json=payload, headers=headers) as resp:
            if resp.status == 200:
                return await resp.json()
    return None


async def main():
    print("=" * 60)
    print("Bybit Easy Earn API 测试")
    print("=" * 60)
    print(f"过滤条件: APY >= {MIN_APY}%, 倒计时 <= {MAX_COUNTDOWN_DAYS}天")
    print()

    data = await fetch_products()
    if not data or data.get("ret_code") != 0:
        print("API 请求失败!")
        return

    products = data.get("result", {}).get("exclusive_products", [])
    current_time = time.time()
    print(f"获取到 {len(products)} 个产品\n")

    matched = []
    for p in products:
        apy = float(p.get("apy", "0%").replace("%", ""))
        end_time = int(p.get("subscribe_end_at", 0))
        countdown = (end_time - current_time) / 86400
        coin_id = p.get("coin", 0)
        coin = COIN_MAP.get(coin_id, f"COIN_{coin_id}")

        print(f"- {coin}: APY={apy}%, 倒计时={countdown:.1f}天")

        if apy >= MIN_APY and countdown <= MAX_COUNTDOWN_DAYS:
            matched.append((coin, apy, countdown))

    print(f"\n符合条件的产品: {len(matched)} 个")
    for coin, apy, countdown in matched:
        print(f"  [命中] {coin}: APY={apy}%, 倒计时={countdown:.1f}天")


if __name__ == "__main__":
    asyncio.run(main())
