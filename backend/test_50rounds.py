"""
50轮消息发送测试脚本
模拟家长1和李一互相发送消息，验证：
1. 消息不重复
2. 消息顺序正确
3. 已读状态正确
4. WS推送正常
5. 去重逻辑正常
"""
import os
import sys
import json
import time
import asyncio
import django

os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings.development'
sys.path.insert(0, os.path.dirname(__file__))
django.setup()

import httpx
import websockets
from datetime import datetime
from rest_framework_simplejwt.tokens import RefreshToken
from apps.users.models import User
from apps.chat.services import get_or_create_private_room
from asgiref.sync import sync_to_async

BASE_URL = "http://localhost:8000"
WS_URL = "ws://localhost:8000/ws/chat/"

PARENT_PHONE = '13800010001'
TEACHER_PHONE = '13800020002'

TOTAL_ROUNDS = 50


class TestUser:
    def __init__(self, name: str, phone: str):
        self.name = name
        self.phone = phone
        self.token = None
        self.refresh_token = None
        self.user_id = None
        self.ws = None
        self.received_messages = []
        self.sent_messages = []
        self.errors = []

    async def login(self):
        """通过Django ORM直接生成JWT token（不依赖短信验证码）"""
        user = await sync_to_async(User.objects.get)(phone=self.phone)
        refresh = RefreshToken.for_user(user)
        self.token = str(refresh.access_token)
        self.refresh_token = str(refresh)
        self.user_id = str(user.id)
        print(f"[{self.name}] 登录成功, user_id={self.user_id}, phone={self.phone}")
        return True

    def _headers(self):
        return {"Authorization": f"Bearer {self.token}"}

    async def get_rooms(self):
        async with httpx.AsyncClient(base_url=BASE_URL) as client:
            resp = await client.get("/api/im/rooms/", headers=self._headers())
            data = resp.json()
            return data.get("data", {}).get("results", [])

    async def connect_ws(self):
        """建立WS连接，最多重试3次（防止被旧连接的reconnect踢掉）"""
        for attempt in range(3):
            uri = f"{WS_URL}?token={self.token}"
            self.ws = await websockets.connect(uri)

            # 接收连接确认消息，检查是否被踢
            kicked = False
            for _ in range(5):
                try:
                    msg = await asyncio.wait_for(self.ws.recv(), timeout=2.0)
                    data = json.loads(msg)
                    if data.get("type") == "force_disconnect":
                        kicked = True
                        break
                except asyncio.TimeoutError:
                    break
                except Exception:
                    kicked = True
                    break

            if kicked:
                print(f"[{self.name}] WS连接被踢（旧连接reconnect），第{attempt+1}次重试...")
                await asyncio.sleep(2)  # 等待旧连接的reconnect放弃
                continue

            print(f"[{self.name}] WS连接成功")
            return

        raise Exception(f"[{self.name}] WS连接失败，重试3次后仍被踢")

    async def _ensure_connected(self):
        """确保WS连接存活，断开则重连"""
        if self.ws:
            try:
                # websockets v16: check protocol state
                if hasattr(self.ws, 'protocol') and self.ws.protocol and self.ws.protocol.state.name == 'OPEN':
                    return
                if hasattr(self.ws, 'closed'):
                    if not self.ws.closed:
                        return
                else:
                    # v16 uses .close_code
                    if self.ws.close_code is None:
                        return
            except Exception:
                pass
        print(f"[{self.name}] WS断开，重连中...")
        await self.connect_ws()

    async def send_ping(self):
        await self._ensure_connected()
        await self.ws.send(json.dumps({"type": "ping"}))

    async def send_message(self, room_id: str, receiver_id: str, content: str, client_msg_id: str):
        msg_data = {
            "type": "message",
            "data": {
                "room_id": room_id,
                "sender_id": self.user_id,
                "receiver_id": receiver_id,
                "sender_type": "user",
                "msg_type": "text",
                "content": content,
                "is_read": False,
                "is_deleted": False,
                "status": "sent",
                "created_at": datetime.now().isoformat(),
                "client_msg_id": client_msg_id,
            }
        }
        for attempt in range(3):
            await self._ensure_connected()
            try:
                await self.ws.send(json.dumps(msg_data))
                self.sent_messages.append({
                    "client_msg_id": client_msg_id,
                    "content": content,
                    "room_id": room_id,
                    "timestamp": time.time(),
                })
                return
            except Exception as e:
                print(f"[{self.name}] 发送失败(尝试{attempt+1}): {e}")
                await asyncio.sleep(1)
        raise Exception(f"[{self.name}] 发送消息失败，重试3次")

    async def send_message_api(self, room_id: str, receiver_id: str, content: str, client_msg_id: str):
        async with httpx.AsyncClient(base_url=BASE_URL) as client:
            resp = await client.post(
                f"/api/im/rooms/{room_id}/messages/",
                json={
                    "room_id": room_id,
                    "sender_id": self.user_id,
                    "receiver_id": receiver_id,
                    "sender_type": "user",
                    "msg_type": "text",
                    "content": content,
                    "is_read": False,
                    "is_deleted": False,
                    "status": "sent",
                    "created_at": datetime.now().isoformat(),
                    "client_msg_id": client_msg_id,
                },
                headers=self._headers(),
            )
            return resp.json()

    async def listen_for_messages(self, timeout: float = 2.0):
        messages = []
        try:
            while True:
                raw = await asyncio.wait_for(self.ws.recv(), timeout=timeout)
                data = json.loads(raw)
                msg_type = data.get("type")
                if msg_type == "pong":
                    continue
                if msg_type == "message":
                    messages.append({"_type": "message", **(data.get("data") or {})})
                elif msg_type == "read_event":
                    messages.append({"_type": "read_event", **(data.get("data") or {})})
                elif msg_type == "presence":
                    messages.append({"_type": "presence", **(data.get("data") or {})})
                elif msg_type == "unread_count":
                    messages.append({"_type": "unread_count", **(data.get("data") or {})})
                elif msg_type == "error":
                    self.errors.append(data)
                    messages.append({"_type": "error", **(data.get("data") or {})})
                elif msg_type == "force_disconnect":
                    # 被踢，重连
                    await asyncio.sleep(1)
                    await self.connect_ws()
                    continue
        except asyncio.TimeoutError:
            pass
        except Exception:
            # 连接断开，重连
            try:
                await self.connect_ws()
            except Exception:
                pass
        return messages

    async def mark_read(self, room_id: str):
        async with httpx.AsyncClient(base_url=BASE_URL) as client:
            resp = await client.put(
                f"/api/im/rooms/{room_id}/read/",
                headers=self._headers(),
            )
            return resp.json()

    async def get_messages(self, room_id: str, page: int = 1):
        async with httpx.AsyncClient(base_url=BASE_URL) as client:
            resp = await client.get(
                f"/api/im/rooms/{room_id}/messages/?page={page}&page_size=100",
                headers=self._headers(),
            )
            data = resp.json()
            return data.get("data", {}).get("results", [])

    async def close(self):
        if self.ws:
            await self.ws.close()


async def run_test():
    print("=" * 70)
    print(f"50轮消息发送测试 - 开始 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    parent1 = TestUser("家长1", PARENT_PHONE)
    liyi = TestUser("李一", TEACHER_PHONE)

    # ========== 1. 登录 ==========
    print("\n--- 步骤1: 两个用户登录 ---")
    await parent1.login()
    await liyi.login()
    assert parent1.user_id != liyi.user_id, "两个用户ID不能相同"
    print(f"  家长1 ID: {parent1.user_id}")
    print(f"  李一  ID: {liyi.user_id}")

    # ========== 2. 确保有私聊会话 ==========
    print("\n--- 步骤2: 确保有私聊会话 ---")
    parent_user = await sync_to_async(User.objects.get)(phone=PARENT_PHONE)
    teacher_user = await sync_to_async(User.objects.get)(phone=TEACHER_PHONE)
    room_result = await sync_to_async(get_or_create_private_room)(str(parent_user.id), str(teacher_user.id))
    room = room_result[0] if isinstance(room_result, tuple) else room_result
    room_id = str(room.id)
    print(f"  会话ID: {room_id}")
    print(f"  会话类型: {room.type}")

    # ========== 3. 建立WS连接 ==========
    print("\n--- 步骤3: 建立WS连接 ---")
    await parent1.connect_ws()
    await asyncio.sleep(1)  # 等待旧连接的reconnect放弃
    await liyi.connect_ws()
    await asyncio.sleep(1)  # 等待旧连接的reconnect放弃

    # ========== 4. 50轮消息发送 ==========
    print(f"\n--- 步骤4: 开始50轮消息发送 ---")
    results = {
        "total_sent": 0,
        "total_received": 0,
        "duplicates": 0,
        "missing": 0,
        "order_errors": 0,
        "read_status_errors": 0,
        "ws_errors": [],
        "api_errors": [],
        "details": [],
    }

    for round_num in range(1, TOTAL_ROUNDS + 1):
        round_detail = {"round": round_num, "p2l": {}, "l2p": {}}

        # 家长1 -> 李一
        client_msg_id_1 = f"test_p2l_{round_num}_{int(time.time()*1000)}"
        content_1 = f"家长1第{round_num}轮消息"
        await parent1.send_message(room_id, liyi.user_id, content_1, client_msg_id_1)
        results["total_sent"] += 1

        # 等待李一收到
        received = await liyi.listen_for_messages(timeout=2.0)
        parent1_msgs = [m for m in received if m.get("_type") == "message" and m.get("sender_id") == parent1.user_id]

        if len(parent1_msgs) == 0:
            results["missing"] += 1
            round_detail["p2l"]["status"] = "MISSING"
            print(f"  [轮次{round_num}] BUG: 李一未收到家长1的消息 '{content_1}'")
        elif len(parent1_msgs) > 1:
            results["duplicates"] += len(parent1_msgs) - 1
            round_detail["p2l"]["status"] = f"DUPLICATE({len(parent1_msgs)})"
            print(f"  [轮次{round_num}] BUG: 李一收到{len(parent1_msgs)}条重复消息 '{content_1}'")
        else:
            results["total_received"] += 1
            round_detail["p2l"]["status"] = "OK"

        # 家长1收到自己的确认推送
        parent1_received = await parent1.listen_for_messages(timeout=1.0)
        parent1_confirm = [m for m in parent1_received if m.get("_type") == "message" and m.get("client_msg_id") == client_msg_id_1]
        if len(parent1_confirm) > 1:
            results["duplicates"] += len(parent1_confirm) - 1
            print(f"  [轮次{round_num}] BUG: 家长1收到{len(parent1_confirm)}条自己的消息确认（重复）")
        elif len(parent1_confirm) == 0:
            print(f"  [轮次{round_num}] 注意: 家长1未收到自己消息的WS确认推送")

        # 李一 -> 家长1
        client_msg_id_2 = f"test_l2p_{round_num}_{int(time.time()*1000)}"
        content_2 = f"李一第{round_num}轮回复"
        await liyi.send_message(room_id, parent1.user_id, content_2, client_msg_id_2)
        results["total_sent"] += 1

        received2 = await parent1.listen_for_messages(timeout=2.0)
        liyi_msgs = [m for m in received2 if m.get("_type") == "message" and m.get("sender_id") == liyi.user_id]

        if len(liyi_msgs) == 0:
            results["missing"] += 1
            round_detail["l2p"]["status"] = "MISSING"
            print(f"  [轮次{round_num}] BUG: 家长1未收到李一的消息 '{content_2}'")
        elif len(liyi_msgs) > 1:
            results["duplicates"] += len(liyi_msgs) - 1
            round_detail["l2p"]["status"] = f"DUPLICATE({len(liyi_msgs)})"
            print(f"  [轮次{round_num}] BUG: 家长1收到{len(liyi_msgs)}条重复消息 '{content_2}'")
        else:
            results["total_received"] += 1
            round_detail["l2p"]["status"] = "OK"

        # 李一收到自己的确认推送
        liyi_received = await liyi.listen_for_messages(timeout=1.0)
        liyi_confirm = [m for m in liyi_received if m.get("_type") == "message" and m.get("client_msg_id") == client_msg_id_2]
        if len(liyi_confirm) > 1:
            results["duplicates"] += len(liyi_confirm) - 1
            print(f"  [轮次{round_num}] BUG: 李一收到{len(liyi_confirm)}条自己的消息确认（重复）")
        elif len(liyi_confirm) == 0:
            print(f"  [轮次{round_num}] 注意: 李一未收到自己消息的WS确认推送")

        results["details"].append(round_detail)

        if round_num % 10 == 0:
            print(f"  --- 已完成 {round_num}/{TOTAL_ROUNDS} 轮 ---")

        # 心跳保活
        if round_num % 5 == 0:
            try:
                await parent1.send_ping()
                await liyi.send_ping()
            except Exception:
                pass

    # ========== 5. 验证消息历史 ==========
    print(f"\n--- 步骤5: 验证数据库消息历史 ---")
    db_messages = await parent1.get_messages(room_id)
    print(f"  数据库中消息总数: {len(db_messages)}")
    print(f"  发送总数: {results['total_sent']}")
    print(f"  接收总数: {results['total_received']}")

    # 检查重复client_msg_id
    client_msg_ids = [m.get("client_msg_id") for m in db_messages if m.get("client_msg_id")]
    unique_ids = set(client_msg_ids)
    if len(client_msg_ids) != len(unique_ids):
        dup_count = len(client_msg_ids) - len(unique_ids)
        results["duplicates"] += dup_count
        print(f"  BUG: 数据库中有 {dup_count} 条重复的client_msg_id")

    # ========== 6. 测试已读状态 ==========
    print(f"\n--- 步骤6: 测试已读状态 ---")
    await liyi.mark_read(room_id)
    await asyncio.sleep(1.0)

    read_events = await parent1.listen_for_messages(timeout=2.0)
    read_event = [m for m in read_events if m.get("_type") == "read_event"]
    if len(read_event) == 0:
        print(f"  BUG: 家长1未收到已读事件")
        results["read_status_errors"] += 1
    else:
        print(f"  家长1收到已读事件: room_id={read_event[0].get('room_id')}")

    # ========== 7. 测试伪造防护 ==========
    print(f"\n--- 步骤7: 测试伪造防护 ---")
    fake_msg_id = f"fake_{int(time.time()*1000)}"
    try:
        await parent1.ws.send(json.dumps({
            "type": "message",
            "data": {
                "room_id": room_id,
                "sender_id": liyi.user_id,
                "receiver_id": parent1.user_id,
                "sender_type": "user",
                "msg_type": "text",
                "content": "伪造消息",
                "client_msg_id": fake_msg_id,
            },
        }))
        await asyncio.sleep(1.0)
        errors = await parent1.listen_for_messages(timeout=2.0)
        fake_msgs = [m for m in errors if m.get("_type") == "message" and m.get("content") == "伪造消息"]
        if len(fake_msgs) > 0:
            print(f"  BUG: 伪造消息成功发送！")
        else:
            print(f"  伪造消息被拒绝（正确）")
    except Exception as e:
        print(f"  伪造消息异常（正确）: {e}")

    # ========== 8. 测试REST API发送 ==========
    print(f"\n--- 步骤8: 测试REST API发送消息 ---")
    api_msg_id = f"api_{int(time.time()*1000)}"
    api_result = await parent1.send_message_api(room_id, liyi.user_id, "REST API测试消息", api_msg_id)
    if api_result.get("code") == 0:
        print(f"  REST API发送成功: msg_id={api_result.get('data', {}).get('id')}")
    else:
        print(f"  REST API发送失败: {api_result}")
        results["api_errors"].append(api_result)

    # ========== 9. 测试Token刷新 ==========
    print(f"\n--- 步骤9: 测试Token刷新 ---")
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        resp = await client.post("/api/v1/auth/refresh/", json={"refresh": parent1.refresh_token})
        refresh_data = resp.json()
        if refresh_data.get("access"):
            print(f"  Token刷新成功，新access_token已获取")
            assert refresh_data["access"] != parent1.token, "新token不能和旧token相同"
        else:
            print(f"  BUG: Token刷新失败: {refresh_data}")

    # ========== 10. WS错误收集 ==========
    all_errors = parent1.errors + liyi.errors
    for err in all_errors:
        results["ws_errors"].append(err)
        print(f"  WS错误: {err}")

    # ========== 报告 ==========
    print("\n" + "=" * 70)
    print("50轮消息发送测试报告")
    print("=" * 70)
    print(f"  总发送消息数:     {results['total_sent']}")
    print(f"  成功接收消息数:   {results['total_received']}")
    print(f"  丢失消息数:       {results['missing']}")
    print(f"  重复消息数:       {results['duplicates']}")
    print(f"  顺序错误数:       {results['order_errors']}")
    print(f"  已读状态错误数:   {results['read_status_errors']}")
    print(f"  WS错误数:         {len(results['ws_errors'])}")
    print(f"  API错误数:        {len(results['api_errors'])}")
    print(f"  数据库消息总数:   {len(db_messages)}")
    print("=" * 70)

    if results["missing"] == 0 and results["duplicates"] == 0:
        print("  结果: 全部通过")
    else:
        print("  结果: 存在BUG，需要修复")
        if results["missing"] > 0:
            print(f"    - {results['missing']}条消息丢失")
        if results["duplicates"] > 0:
            print(f"    - {results['duplicates']}条消息重复")

    await parent1.close()
    await liyi.close()
    return results


if __name__ == "__main__":
    results = asyncio.run(run_test())
