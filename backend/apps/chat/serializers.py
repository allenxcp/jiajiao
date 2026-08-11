"""聊天序列化器"""
from rest_framework import serializers
from apps.chat.models import ChatRoom, ChatMember, Message, Contact, FriendRequest
from apps.ai.models import AIKnowledgeBase
from apps.accounts.services import UserCacheService


class MessageSerializer(serializers.ModelSerializer):
    """消息序列化器

    包含 sender_name 和 sender_avatar（从 UserCache 获取）。
    """
    sender_name = serializers.SerializerMethodField()
    sender_avatar = serializers.SerializerMethodField()
    reply_to_id = serializers.UUIDField(read_only=True)
    room_id = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = [
            'id', 'room_id', 'sender_id', 'receiver_id', 'sender_type', 'sender_name',
            'sender_avatar', 'msg_type', 'content', 'reply_to_id',
            'is_deleted', 'is_read', 'status', 'seq', 'client_msg_id', 'created_at',
        ]
        read_only_fields = ['id', 'seq', 'client_msg_id', 'created_at']

    def get_room_id(self, obj):
        return str(obj.room_id) if obj.room_id else None

    def get_sender_name(self, obj):
        if obj.sender_type == 'ai' and obj.sender_id == 'ai_bot':
            user_info = UserCacheService.get_user_info('ai_bot')
            if user_info:
                return user_info.get('display_name') or user_info.get('username') or '小迪助手'
            return '小迪助手'
        if obj.sender_type == 'ai':
            return '小迪助手'
        if obj.sender_type == 'system':
            return '系统通知'
        if obj.sender_id:
            return UserCacheService.get_display_name(obj.sender_id)
        return ''

    def get_sender_avatar(self, obj):
        if obj.sender_type == 'ai' and obj.sender_id == 'ai_bot':
            user_info = UserCacheService.get_user_info('ai_bot')
            if user_info:
                return user_info.get('avatar') or '/static/ai-avatar.png'
            return '/static/ai-avatar.png'
        if obj.sender_type == 'ai':
            return '/static/ai-avatar.png'
        if obj.sender_type == 'system':
            return '/static/system-avatar.png'
        if obj.sender_id:
            return UserCacheService.get_avatar(obj.sender_id)
        return ''


class ChatMemberSerializer(serializers.ModelSerializer):
    """会话成员序列化器"""
    username = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()

    class Meta:
        model = ChatMember
        fields = [
            'id', 'room', 'user_id', 'role', 'username', 'avatar',
            'last_read_at', 'unread_count', 'is_muted', 'joined_at',
        ]
        read_only_fields = ['id', 'joined_at']

    def get_username(self, obj):
        return UserCacheService.get_display_name(obj.user_id)

    def get_avatar(self, obj):
        return UserCacheService.get_avatar(obj.user_id)


class ChatRoomSerializer(serializers.ModelSerializer):
    """会话序列化器

    包含 last_message, unread_count, member_count。
    """
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    member_count = serializers.SerializerMethodField()
    display_name = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    is_muted = serializers.SerializerMethodField()
    is_pinned = serializers.SerializerMethodField()
    other_online = serializers.SerializerMethodField()
    other_user_id = serializers.SerializerMethodField()
    other_user_role = serializers.SerializerMethodField()
    other_user_target_id = serializers.SerializerMethodField()
    other_user_info = serializers.SerializerMethodField()

    class Meta:
        model = ChatRoom
        fields = [
            'id', 'type', 'name', 'avatar', 'display_name',
            'related_type', 'related_id', 'is_active',
            'last_message', 'last_message_at', 'unread_count',
            'member_count', 'is_muted', 'is_pinned', 'other_online', 'other_user_id',
            'other_user_role', 'other_user_target_id', 'other_user_info', 'created_at',
        ]
        read_only_fields = ['id', 'created_at', 'last_message_at']

    def get_last_message(self, obj):
        request = self.context.get('request')
        user_id = None
        is_muted = False
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            user_id = request.user.id
            member = obj.members.filter(user_id=user_id).first()
            if member:
                is_muted = member.is_muted

        if is_muted and user_id:
            latest = obj.messages.filter(sender_id=user_id).filter(is_deleted=False).first()
        else:
            latest = obj.messages.filter(is_deleted=False).first()

        if latest:
            content = latest.content
            if latest.msg_type == 'quick_reply':
                try:
                    import json
                    parsed = json.loads(content)
                    content = parsed.get('content', '') or f'[{latest.get_msg_type_display()}]'
                except (json.JSONDecodeError, TypeError):
                    content = f'[{latest.get_msg_type_display()}]'
            elif latest.msg_type != 'text':
                try:
                    import json
                    parsed = json.loads(content)
                    content = parsed.get('name', '') or parsed.get('title', '') or f'[{latest.get_msg_type_display()}]'
                except (json.JSONDecodeError, TypeError):
                    content = f'[{latest.get_msg_type_display()}]'
            return {
                'content': content,
                'msg_type': latest.msg_type,
                'sender_type': latest.sender_type,
                'created_at': latest.created_at.isoformat() if latest.created_at else None,
            }
        return None

    def get_unread_count(self, obj):
        request = self.context.get('request')
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            member = obj.members.filter(user_id=request.user.id).first()
            if member and member.is_muted:
                return 0
            return member.unread_count if member else 0
        return 0

    def get_is_muted(self, obj):
        request = self.context.get('request')
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            member = obj.members.filter(user_id=request.user.id).first()
            return member.is_muted if member else False
        return False

    def get_is_pinned(self, obj):
        request = self.context.get('request')
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            member = obj.members.filter(user_id=request.user.id).first()
            return member.is_pinned if member else False
        return False

    def get_member_count(self, obj):
        return obj.members.count()

    def get_other_online(self, obj):
        """获取会话中对方是否在线（私聊/AI会话有效）"""
        from apps.accounts.models import UserCache
        from django.core.cache import cache
        request = self.context.get('request')
        if not (request and hasattr(request, 'user') and request.user.is_authenticated):
            return False
        if obj.type == 'ai':
            return True
        if obj.type in ('private', 'group'):
            other = obj.members.exclude(user_id=request.user.id).first()
            if other:
                # 优先检查Redis中的channel状态，这是实时在线状态
                key = f'ws_channels:{other.user_id}'
                channels = cache.get(key, []) or []
                if channels:
                    return True
                # Redis中无channel，再检查数据库状态（可能是异常断开未更新）
                uc = UserCache.objects.filter(user_id=other.user_id).first()
                if uc and uc.is_online:
                    # 数据库显示在线但Redis无channel，说明是异常断开，修正状态
                    uc.is_online = False
                    uc.save()
                    return False
                return uc.is_online if uc else False
        return False

    def get_other_user_id(self, obj):
        """获取私聊中对方的user_id，前端用于填充receiver_id"""
        request = self.context.get('request')
        if not (request and hasattr(request, 'user') and request.user.is_authenticated):
            return None
        if obj.type == 'private':
            other = obj.members.exclude(user_id=request.user.id).first()
            if other:
                return other.user_id
        return None

    def get_other_user_role(self, obj):
        """获取私聊中对方的角色"""
        request = self.context.get('request')
        if not (request and hasattr(request, 'user') and request.user.is_authenticated):
            return None
        if obj.type == 'private':
            other = obj.members.exclude(user_id=request.user.id).first()
            if other:
                user_info = UserCacheService.get_user_info(other.user_id)
                return user_info.get('role', 'student') if user_info else 'student'
        return None

    def get_other_user_target_id(self, obj):
        """获取对方关联的目标ID：老师为teacher_profile_id，学生为最新需求id"""
        request = self.context.get('request')
        if not (request and hasattr(request, 'user') and request.user.is_authenticated):
            return None
        if obj.type != 'private':
            return None
        other = obj.members.exclude(user_id=request.user.id).first()
        if not other:
            return None
        role = self.get_other_user_role(obj)
        if role == 'teacher':
            try:
                from apps.users.models import TeacherProfile
                profile = TeacherProfile.objects.get(user_id=other.user_id)
                return str(profile.id)
            except TeacherProfile.DoesNotExist:
                return None
        if role == 'student':
            try:
                from apps.demand.models import TutorDemand
                demand = TutorDemand.objects.filter(user_id=other.user_id).order_by('-created_at').first()
                return str(demand.id) if demand else None
            except Exception:
                return None
        return None

    def get_other_user_info(self, obj):
        """获取对方简介信息，用于聊天头部滚动展示"""
        request = self.context.get('request')
        if not (request and hasattr(request, 'user') and request.user.is_authenticated):
            return None
        if obj.type != 'private':
            return None
        other = obj.members.exclude(user_id=request.user.id).first()
        if not other:
            return None
        role = self.get_other_user_role(obj)
        user_info = UserCacheService.get_user_info(other.user_id)
        name = user_info.get('username', '') if user_info else ''
        if role == 'teacher':
            try:
                from apps.users.models import TeacherProfile
                profile = TeacherProfile.objects.get(user_id=other.user_id)
                subjects = ' · '.join(profile.subjects or [])
                school = profile.graduate_school or ''
                return f'{name} | {subjects} | 教龄{profile.teaching_years or 0}年 | {school} | ¥{profile.price_min or 0}-{profile.price_max or 0}/时'
            except TeacherProfile.DoesNotExist:
                return name
        if role == 'student':
            try:
                from apps.demand.models import TutorDemand
                demands = TutorDemand.objects.filter(user_id=other.user_id).order_by('-created_at')[:5]
                if demands:
                    parts = [name]
                    for idx, demand in enumerate(demands, start=1):
                        parts.append(f'需求{idx}：{demand.grade_level or ""} {demand.subject or ""} 预算¥{demand.budget_min or 0}-{demand.budget_max or 0}')
                    return ' | '.join(parts)
                return name
            except Exception:
                return name
        return name

    def get_display_name(self, obj):
        if obj.name:
            return obj.name
        if obj.type == 'ai':
            return '小迪助手'
        if obj.type == 'system':
            return '系统通知'
        # 私聊显示对方名称
        request = self.context.get('request')
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            other_member = obj.members.exclude(user_id=request.user.id).first()
            if other_member:
                # 优先用 UserCacheService
                name = UserCacheService.get_display_name(other_member.user_id)
                if name and not name.startswith('用户'):
                    return name
                # 兜底：直接查数据库
                return self._get_name_from_db(other_member.user_id)
        return '未知会话'

    def _get_name_from_db(self, user_id):
        """直接查 User 和 TeacherProfile 获取显示名称"""
        try:
            from apps.users.models import User, TeacherProfile
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return f'用户{str(user_id)[-4:]}'
            if user.role == 'teacher':
                try:
                    profile = TeacherProfile.objects.get(user=user)
                    if profile.use_teacher_title and user.username:
                        return user.username[0] + '老师'
                    return user.username or f'用户{str(user_id)[-4:]}'
                except TeacherProfile.DoesNotExist:
                    pass
            return user.username or f'用户{str(user_id)[-4:]}'
        except Exception:
            return f'用户{str(user_id)[-4:]}'

    def get_avatar(self, obj):
        if obj.avatar:
            return obj.avatar
        if obj.type == 'ai':
            return '/static/ai-avatar.png'
        if obj.type == 'system':
            return '/static/system-avatar.png'
        # 私聊显示对方头像
        request = self.context.get('request')
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            other_member = obj.members.exclude(user_id=request.user.id).first()
            if other_member:
                avatar = UserCacheService.get_avatar(other_member.user_id)
                if avatar:
                    return avatar
                # 兜底：直接查数据库
                try:
                    from apps.users.models import User
                    user = User.objects.get(id=other_member.user_id)
                    if user and user.avatar:
                        return user.avatar
                except (User.DoesNotExist, Exception):
                    pass
        return ''


class ContactSerializer(serializers.ModelSerializer):
    """联系人序列化器"""
    nickname = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()
    is_online = serializers.SerializerMethodField()

    class Meta:
        model = Contact
        fields = [
            'id', 'user_id', 'target_user_id', 'relation_type',
            'remark', 'nickname', 'avatar', 'role', 'is_online',
            'is_pinned', 'allow_temporary', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_nickname(self, obj):
        return UserCacheService.get_display_name(obj.target_user_id)

    def get_avatar(self, obj):
        return UserCacheService.get_avatar(obj.target_user_id)

    def get_role(self, obj):
        user_info = UserCacheService.get_user_info(obj.target_user_id)
        return user_info.get('role', 'student') if user_info else 'student'

    def get_is_online(self, obj):
        from apps.accounts.models import UserCache
        user_cache = UserCache.objects.filter(user_id=obj.target_user_id).first()
        return user_cache.is_online if user_cache else False


class FriendRequestSerializer(serializers.ModelSerializer):
    """好友请求序列化器"""
    from_nickname = serializers.SerializerMethodField()
    from_avatar = serializers.SerializerMethodField()

    class Meta:
        model = FriendRequest
        fields = [
            'id', 'from_user_id', 'to_user_id', 'from_nickname',
            'from_avatar', 'message', 'status', 'created_at', 'handled_at',
        ]
        read_only_fields = ['id', 'created_at', 'handled_at']

    def get_from_nickname(self, obj):
        return UserCacheService.get_display_name(obj.from_user_id)

    def get_from_avatar(self, obj):
        return UserCacheService.get_avatar(obj.from_user_id)


class AIKnowledgeBaseSerializer(serializers.ModelSerializer):
    """AI 知识库序列化器"""

    class Meta:
        model = AIKnowledgeBase
        fields = '__all__'
        read_only_fields = ['id', 'created_at']
