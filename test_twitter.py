"""
Twitter API 测试 (via twitterapi.io)
"""
import asyncio
import aiohttp

API_KEY = "new1_421640517de34a2c81f42bfcbff46bbb"
BASE_URL = "https://api.twitterapi.io"

async def test_api():
    print("=" * 50)
    print("Twitter API 测试 (twitterapi.io)")
    print("=" * 50)

    headers = {
        "X-API-Key": API_KEY,
        "Accept-Encoding": "gzip, deflate",
    }

    async with aiohttp.ClientSession(headers=headers) as session:
        # 获取用户最新推文（排除回复）
        print("\n获取 elonmusk 最新推文（排除回复）...")
        url = f"{BASE_URL}/twitter/user/last_tweets?userName=elonmusk"
        async with session.get(url) as resp:
            if resp.status == 200:
                data = await resp.json()
                tweets = data.get("data", {}).get("tweets", [])
                # 过滤掉回复
                original_tweets = [t for t in tweets if not t.get("isReply")]
                print(f"获取到 {len(original_tweets)} 条原创推文\n")
                for t in original_tweets[:3]:
                    print(f"ID: {t.get('id')}")
                    print(f"时间: {t.get('createdAt')}")
                    print(f"内容: {t.get('text')[:80]}...")
                    print(f"链接: {t.get('url')}")
                    print("-" * 40)
            else:
                print(f"失败: {resp.status}")

if __name__ == "__main__":
    asyncio.run(test_api())
