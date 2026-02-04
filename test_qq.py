"""
QQ 机器人连接测试
运行: python test_qq.py
"""
import asyncio
import aiohttp

# 直接在这里配置，方便测试
ONEBOT_URL = "http://107.172.1.7:1999"
ACCESS_TOKEN = "1234567891234"
TEST_GROUP_ID = 1034039853


async def test_connection():
    """测试 OneBot 连接"""
    headers = {}
    if ACCESS_TOKEN:
        headers["Authorization"] = f"Bearer {ACCESS_TOKEN}"

    async with aiohttp.ClientSession(headers=headers) as session:
        # 1. 测试获取登录信息
        print("1. 测试获取登录信息...")
        try:
            async with session.get(f"{ONEBOT_URL}/get_login_info") as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get("status") == "ok":
                        info = data.get("data", {})
                        print(f"   登录成功: {info.get('nickname')} ({info.get('user_id')})")
                    else:
                        print(f"   失败: {data}")
                else:
                    print(f"   HTTP 错误: {resp.status}")
        except Exception as e:
            print(f"   连接失败: {e}")
            print("   请检查 OneBot 服务是否启动")
            return

        # 2. 测试发送群消息
        print(f"\n2. 测试发送群消息到 {TEST_GROUP_ID}...")
        try:
            payload = {
                "group_id": TEST_GROUP_ID,
                "message": "【测试消息】监控脚本连接测试成功！"
            }
            async with session.post(f"{ONEBOT_URL}/send_group_msg", json=payload) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get("status") == "ok":
                        print(f"   发送成功! message_id: {data.get('data', {}).get('message_id')}")
                    else:
                        print(f"   发送失败: {data.get('message')}")
                else:
                    print(f"   HTTP 错误: {resp.status}")
        except Exception as e:
            print(f"   发送异常: {e}")


if __name__ == "__main__":
    print("=" * 50)
    print("QQ 机器人 (OneBot) 连接测试")
    print("=" * 50)
    print(f"OneBot 地址: {ONEBOT_URL}")
    print(f"测试群号: {TEST_GROUP_ID}")
    print()
    asyncio.run(test_connection())
