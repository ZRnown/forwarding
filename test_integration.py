"""
集成测试 - 验证监控系统初始化
"""
import asyncio
from config import config
from twitter_monitor import TwitterMonitor
from bybit_monitor import BybitMonitor


async def test_twitter_init():
    """测试 Twitter 监控初始化"""
    print("=" * 50)
    print("Twitter 监控初始化测试")
    print("=" * 50)

    monitor = TwitterMonitor(config.twitter.api_key)

    for user in config.twitter.monitor_users:
        username = user.lstrip("@")
        print(f"\n初始化用户: @{username}")
        await monitor.init_user(username)
        print(f"已记录推文数: {len(monitor._seen_ids)}")

    # 模拟检查新推文（应该返回空，因为刚初始化）
    print("\n检查新推文（应为空）...")
    for user in config.twitter.monitor_users:
        username = user.lstrip("@")
        new_tweets = await monitor.check_new_tweets(username)
        print(f"@{username}: {len(new_tweets)} 条新推文")

    await monitor.close()
    print("\nTwitter 测试完成 ✓")


async def test_bybit():
    """测试 Bybit 监控"""
    print("\n" + "=" * 50)
    print("Bybit 监控测试")
    print("=" * 50)

    monitor = BybitMonitor(
        config.bybit.api_url,
        config.bybit.min_apy,
        config.bybit.max_countdown_days
    )

    products = await monitor.check_products()
    print(f"符合条件的产品: {len(products)} 个")
    for p in products:
        print(f"  - {p.coin}: APY={p.apy}%")

    await monitor.close()
    print("\nBybit 测试完成 ✓")


async def main():
    print(f"配置信息:")
    print(f"  Twitter 用户: {config.twitter.monitor_users}")
    print(f"  Twitter 轮询间隔: {config.twitter.poll_interval}秒")
    print(f"  Bybit 最小APY: {config.bybit.min_apy}%")
    print(f"  Bybit 轮询间隔: {config.bybit.poll_interval}秒")

    await test_twitter_init()
    await test_bybit()

    print("\n" + "=" * 50)
    print("所有测试通过！可以运行 python main.py 启动监控")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
