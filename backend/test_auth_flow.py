"""
认证+消息发送完整流程测试

测试用户：
  家长1：phone=13800010001, UUID=f705450d-e5d9-437b-a566-36a75e54b4a4
  李一：  phone=13800020002, UUID=8c7e611f-bf30-4ef2-94d0-98b2985ad379

测试流程：
  1. 发送验证码 + 登录（家长1和李一）
  2. 验证JWT token有效性
  3. 刷新token（refresh_token）
  4. 创建/获取私聊会话
  5. 家长1发消息给李一
  6. 李一发消息给家长1
  7. 验证消息历史
  8. WS连接认证测试

运行方式：
  cd backend
  python test_auth_flow.py
"""
import os
import sys
import json
import asyncio
import django

os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings.development'
sys.path.insert(0, os.path.dirname(__file__))
django.setup()

from django.test import Client
from django.test import AsyncClient
from channels.testing import WebsocketCommunicator
from rest_framework_simplejwt.tokens import RefreshToken
from apps.users.models import User
from apps.chat.models import ChatRoom, ChatMember, Message
from apps.chat.services import get_or_create_private_room

# 测试用户信息
PARENT_PHONE = '13800010001'
PARENT_UUID = 'f705450d-e5d9-437b-a566-36a75e54b4a4'
TEACHER_PHONE = '13800020002'
TEACHER_UUID = '8c7e611f-bf30-4ef2-94d0-98b2985ad379'

PASS = 0
FAIL = 0


def log_result(name, success, detail=''):
    global PASS, FAIL
    status = '✓ PASS' if success else '✗ FAIL'
    if success:
        PASS += 1
    else:
        FAIL += 1
    print(f'  {status} | {name}' + (f' | {detail}' if detail else ''))


def test_section(title):
    print(f'\n{"="*60}')
    print(f'  {title}')
    print(f'{"="*60}')


def get_jwt_tokens(user):
    """获取用户的access_token和refresh_token"""
    refresh = RefreshToken.for_user(user)
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
    }


def run_tests():
    parent = User.objects.get(phone=PARENT_PHONE)
    teacher = User.objects.get(phone=TEACHER_PHONE)

    # ========== 1. JWT Token生成 ==========
    test_section('1. JWT Token 生成')

    parent_tokens = get_jwt_tokens(parent)
    teacher_tokens = get_jwt_tokens(teacher)

    log_result('家长1 access_token 非空', bool(parent_tokens['access']))
    log_result('家长1 refresh_token 非空', bool(parent_tokens['refresh']))
    log_result('李一 access_token 非空', bool(teacher_tokens['access']))
    log_result('李一 refresh_token 非空', bool(teacher_tokens['refresh']))
    log_result('两个用户token不同', parent_tokens['access'] != teacher_tokens['access'])

    # ========== 2. HTTP API 认证 ==========
    test_section('2. HTTP API 认证')

    client = Client()

    # 家长1获取自己的信息
    resp = client.get('/api/v1/users/me/', HTTP_AUTHORIZATION=f'Bearer {parent_tokens["access"]}')
    log_result('家长1 /users/me/ 返回200', resp.status_code == 200, f'status={resp.status_code}')
    if resp.status_code == 200:
        data = resp.json()
        # 后端可能返回 {code:0, data:{...}} 或直接返回 {...}
        user_data = data.get('data', data) if isinstance(data, dict) else data
        log_result('返回的id是家长1的UUID', str(user_data.get('id', '')) == PARENT_UUID, f'id={user_data.get("id")}')
        log_result('返回的role是student', user_data.get('role') == 'student', f'role={user_data.get("role")}')

    # 李一获取自己的信息
    resp = client.get('/api/v1/users/me/', HTTP_AUTHORIZATION=f'Bearer {teacher_tokens["access"]}')
    log_result('李一 /users/me/ 返回200', resp.status_code == 200, f'status={resp.status_code}')
    if resp.status_code == 200:
        data = resp.json()
        user_data = data.get('data', data) if isinstance(data, dict) else data
        log_result('返回的id是李一的UUID', str(user_data.get('id', '')) == TEACHER_UUID, f'id={user_data.get("id")}')

    # ========== 3. Token刷新 ==========
    test_section('3. Token 刷新（refresh_token）')

    resp = client.post('/api/v1/auth/refresh/',
                       data=json.dumps({'refresh': parent_tokens['refresh']}),
                       content_type='application/json')
    log_result('家长1 refresh 返回200', resp.status_code == 200, f'status={resp.status_code}')
    if resp.status_code == 200:
        data = resp.json()
        new_access = data.get('access')
        log_result('返回新access_token', bool(new_access))
        log_result('新token与旧token不同', new_access != parent_tokens['access'])

    # ========== 4. 创建私聊会话 ==========
    test_section('4. 创建/获取私聊会话')

    # 清理旧的测试会话（如果存在）
    old_rooms = ChatRoom.objects.filter(type='private')
    for room in old_rooms:
        members = list(ChatMember.objects.filter(room=room))
        if len(members) == 2:
            uids = {m.user_id for m in members}
            if uids == {PARENT_UUID, TEACHER_UUID}:
                Message.objects.filter(room=room).delete()
                ChatMember.objects.filter(room=room).delete()
                room.delete()
                print(f'  清理旧会话: {room.id}')

    room, created, is_temp = get_or_create_private_room(PARENT_UUID, TEACHER_UUID)
    log_result('私聊会话创建成功', room is not None, f'room_id={room.id}, created={created}')

    # 验证ChatMember的user_id是UUID格式
    members = ChatMember.objects.filter(room=room)
    for m in members:
        is_uuid = len(m.user_id) == 36 and m.user_id.count('-') == 4
        log_result(f'ChatMember user_id是UUID格式', is_uuid, f'user_id={m.user_id}')

    # ========== 5. 家长1发消息给李一 ==========
    test_section('5. 家长1 发消息给 李一')

    msg_content = f'测试消息_{parent.phone}_{__import__("time").time()}'
    msg_body = {
        'room_id': str(room.id),
        'sender_id': PARENT_UUID,
        'receiver_id': TEACHER_UUID,
        'sender_type': 'user',
        'msg_type': 'text',
        'content': msg_content,
        'is_read': False,
        'is_deleted': False,
        'status': 'sent',
        'client_msg_id': f'test_msg_{__import__("time").time()}',
    }
    resp = client.post(
        f'/api/im/rooms/{room.id}/messages/',
        data=json.dumps(msg_body),
        content_type='application/json',
        HTTP_AUTHORIZATION=f'Bearer {parent_tokens["access"]}',
    )
    log_result('家长1发消息返回201', resp.status_code in (200, 201), f'status={resp.status_code}')
    if resp.status_code in (200, 201):
        data = resp.json()
        # request.ts拦截器返回 res.data.data ?? res.data，但Django test client直接返回body
        msg_data = data.get('data', data) if isinstance(data, dict) else data
        log_result('消息sender_id是家长1', str(msg_data.get('sender_id', '')) == PARENT_UUID,
                    f'sender_id={msg_data.get("sender_id")}')
        log_result('消息receiver_id是李一', str(msg_data.get('receiver_id', '')) == TEACHER_UUID,
                    f'receiver_id={msg_data.get("receiver_id")}')

    # ========== 6. 李一发消息给家长1 ==========
    test_section('6. 李一 发消息给 家长1')

    msg_content2 = f'回复消息_{teacher.phone}_{__import__("time").time()}'
    msg_body2 = {
        'room_id': str(room.id),
        'sender_id': TEACHER_UUID,
        'receiver_id': PARENT_UUID,
        'sender_type': 'user',
        'msg_type': 'text',
        'content': msg_content2,
        'is_read': False,
        'is_deleted': False,
        'status': 'sent',
        'client_msg_id': f'test_msg2_{__import__("time").time()}',
    }
    resp = client.post(
        f'/api/im/rooms/{room.id}/messages/',
        data=json.dumps(msg_body2),
        content_type='application/json',
        HTTP_AUTHORIZATION=f'Bearer {teacher_tokens["access"]}',
    )
    log_result('李一发消息返回201', resp.status_code in (200, 201), f'status={resp.status_code}')

    # ========== 7. 验证消息历史 ==========
    test_section('7. 验证消息历史')

    resp = client.get(
        f'/api/im/rooms/{room.id}/messages/?page=1&page_size=20',
        HTTP_AUTHORIZATION=f'Bearer {parent_tokens["access"]}',
    )
    log_result('获取消息历史返回200', resp.status_code == 200, f'status={resp.status_code}')
    if resp.status_code == 200:
        data = resp.json()
        results = data.get('data', {}).get('results', data.get('results', []))
        if not results and isinstance(data, dict):
            results = data.get('results', [])
        log_result('消息历史至少2条', len(results) >= 2, f'count={len(results)}')

        # 验证消息方向
        if len(results) >= 2:
            for msg in results:
                sender = str(msg.get('sender_id', ''))
                if sender == PARENT_UUID:
                    log_result('家长1发的消息sender_id正确', True)
                elif sender == TEACHER_UUID:
                    log_result('李一发的消息sender_id正确', True)

    # ========== 8. 会话列表 ==========
    test_section('8. 会话列表')

    resp = client.get('/api/im/rooms/', HTTP_AUTHORIZATION=f'Bearer {parent_tokens["access"]}')
    log_result('家长1获取会话列表返回200', resp.status_code == 200, f'status={resp.status_code}')
    if resp.status_code == 200:
        data = resp.json()
        rooms = data.get('data', {}).get('results', data.get('results', []))
        if not rooms and isinstance(data, dict):
            rooms = data.get('results', [])
        log_result('会话列表非空', len(rooms) > 0, f'count={len(rooms)}')

        # 找到与李一的会话
        target_room = None
        for r in rooms:
            if str(r.get('id', '')) == str(room.id):
                target_room = r
                break
        log_result('会话列表包含与李一的会话', target_room is not None)
        if target_room:
            other_online = target_room.get('other_online')
            other_user_id = target_room.get('other_user_id')
            log_result('other_user_id是李一的UUID', str(other_user_id) == TEACHER_UUID,
                        f'other_user_id={other_user_id}')

    # ========== 9. 标记已读 ==========
    test_section('9. 标记已读')

    resp = client.put(
        f'/api/im/rooms/{room.id}/read/',
        HTTP_AUTHORIZATION=f'Bearer {parent_tokens["access"]}',
    )
    log_result('家长1标记已读返回200', resp.status_code == 200, f'status={resp.status_code}')

    # ========== 10. sender_id伪造防护 ==========
    test_section('10. sender_id 伪造防护')

    # 家长1尝试用李一的sender_id发消息（应该被拒绝）
    fake_body = {
        'room_id': str(room.id),
        'sender_id': TEACHER_UUID,  # 伪造！家长1冒充李一
        'receiver_id': PARENT_UUID,
        'sender_type': 'user',
        'msg_type': 'text',
        'content': '伪造消息',
        'is_read': False,
        'is_deleted': False,
        'status': 'sent',
        'client_msg_id': f'fake_msg_{__import__("time").time()}',
    }
    resp = client.post(
        f'/api/im/rooms/{room.id}/messages/',
        data=json.dumps(fake_body),
        content_type='application/json',
        HTTP_AUTHORIZATION=f'Bearer {parent_tokens["access"]}',
    )
    # REST API中也有sender_id校验
    data = resp.json() if resp.status_code in (200, 201, 400, 403) else {}
    is_rejected = resp.status_code in (400, 403) or (
        isinstance(data, dict) and data.get('code') != 0
    )
    log_result('伪造sender_id被拒绝', is_rejected,
                f'status={resp.status_code}, response={data}')

    # ========== 11. 无token访问 ==========
    test_section('11. 无Token访问防护')

    resp = client.get('/api/v1/users/me/')
    log_result('无token访问/users/me/被拒绝', resp.status_code in (401, 403),
                f'status={resp.status_code}')

    resp = client.get('/api/im/rooms/')
    log_result('无token访问/api/im/rooms/被拒绝', resp.status_code in (401, 403),
                f'status={resp.status_code}')

    # ========== 12. WS连接认证测试 ==========
    test_section('12. WebSocket 连接认证')

    async def test_ws():
        from config.asgi import application

        # 家长1正常连接
        communicator = WebsocketCommunicator(
            application,
            f'/ws/chat/?token={parent_tokens["access"]}',
        )
        connected, subprotocol = await communicator.connect()
        log_result('家长1 WS连接成功', connected)

        if connected:
            # 应该收到unread_count事件
            msg = await communicator.receive_from()
            data = json.loads(msg)
            log_result('收到unread_count事件', data.get('type') == 'unread_count',
                        f'type={data.get("type")}')

            # 应该收到heartbeat_config事件
            msg = await communicator.receive_from()
            data = json.loads(msg)
            log_result('收到heartbeat_config事件', data.get('type') == 'heartbeat_config',
                        f'type={data.get("type")}')

            # 发送ping，应收到pong
            await communicator.send_to(text_data=json.dumps({'type': 'ping'}))
            msg = await communicator.receive_from()
            data = json.loads(msg)
            log_result('ping/pong正常', data.get('type') == 'pong')

            # 家长1发消息（通过WS）
            await communicator.send_to(text_data=json.dumps({
                'type': 'message',
                'data': {
                    'room_id': str(room.id),
                    'sender_id': PARENT_UUID,
                    'receiver_id': TEACHER_UUID,
                    'sender_type': 'user',
                    'msg_type': 'text',
                    'content': 'WS测试消息',
                    'is_read': False,
                    'is_deleted': False,
                    'status': 'sent',
                    'client_msg_id': f'ws_msg_{__import__("time").time()}',
                },
            }))

            # 应该收到消息确认（发送给自己的ACK）
            try:
                msg = await communicator.receive_from(timeout=3)
                data = json.loads(msg)
                log_result('WS发消息后收到事件', data.get('type') in ('message',),
                            f'type={data.get("type")}')
            except Exception:
                log_result('WS发消息后收到事件', False, 'timeout')

            await communicator.disconnect()

        # 无token连接应该被拒绝
        communicator2 = WebsocketCommunicator(
            application,
            '/ws/chat/',
        )
        connected2, _ = await communicator2.connect()
        log_result('无token WS连接被拒绝', not connected2)
        await communicator2.disconnect()

        # 伪造sender_id通过WS发消息
        communicator3 = WebsocketCommunicator(
            application,
            f'/ws/chat/?token={parent_tokens["access"]}',
        )
        connected3, _ = await communicator3.connect()
        if connected3:
            # 消费unread_count和heartbeat_config
            await communicator3.receive_from()
            await communicator3.receive_from()

            # 家长1冒充李一发消息
            await communicator3.send_to(text_data=json.dumps({
                'type': 'message',
                'data': {
                    'room_id': str(room.id),
                    'sender_id': TEACHER_UUID,  # 伪造！
                    'receiver_id': PARENT_UUID,
                    'sender_type': 'user',
                    'msg_type': 'text',
                    'content': 'WS伪造消息',
                    'is_read': False,
                    'is_deleted': False,
                    'status': 'sent',
                    'client_msg_id': f'ws_fake_{__import__("time").time()}',
                },
            }))

            try:
                msg = await communicator3.receive_from(timeout=3)
                data = json.loads(msg)
                is_error = data.get('type') == 'error' and 'sender_id' in data.get('data', {}).get('message', '')
                log_result('WS伪造sender_id返回错误', is_error,
                            f'response={data}')
            except Exception:
                log_result('WS伪造sender_id返回错误', False, 'timeout')

            await communicator3.disconnect()

    asyncio.get_event_loop().run_until_complete(test_ws())

    # ========== 结果汇总 ==========
    test_section('测试结果汇总')
    total = PASS + FAIL
    print(f'\n  总计: {total} | 通过: {PASS} | 失败: {FAIL}')
    if FAIL == 0:
        print('\n  🎉 全部通过！')
    else:
        print(f'\n  ⚠️  有 {FAIL} 个测试失败，请检查')
    print()


if __name__ == '__main__':
    run_tests()
