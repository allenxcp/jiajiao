"""聊天核心模型"""
import uuid
from django.db import models


class ChatRoom(models.Model):
    """聊天会话"""
    ROOM_TYPES = [
        ('private', '一对一私聊'),
        ('group', '群组聊天'),
        ('system', '系统会话'),
        ('ai', 'AI助手会话'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    type = models.CharField('会话类型', max_length=10, choices=ROOM_TYPES)
    name = models.CharField('群组名称', max_length=100, blank=True, null=True)
    avatar = models.CharField('群组头像', max_length=255, blank=True, null=True)

    related_type = models.CharField('关联业务类型', max_length=20, blank=True, null=True)
    related_id = models.CharField('关联业务ID', max_length=64, blank=True, null=True)

    is_active = models.BooleanField('是否活跃', default=True)
    last_message_at = models.DateTimeField('最后消息时间', auto_now_add=True)

    assigned_admin_id = models.CharField('转接管理员ID', max_length=64, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'im_chat_rooms'
        indexes = [models.Index(fields=['related_type', 'related_id'])]


class ChatMember(models.Model):
    """会话成员"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='members')
    user_id = models.CharField('主系统用户ID', max_length=64)
    role = models.CharField('群内角色', max_length=10, default='member')
    last_read_at = models.DateTimeField('最后已读时间', null=True, blank=True)
    unread_count = models.IntegerField('未读消息数', default=0)
    is_muted = models.BooleanField('是否免打扰', default=False)
    is_pinned = models.BooleanField('是否置顶', default=False)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'im_chat_members'
        unique_together = [['room', 'user_id']]
        indexes = [models.Index(fields=['user_id', 'unread_count'])]


class Message(models.Model):
    """消息记录"""
    MSG_TYPES = [
        ('text', '文字'),
        ('image', '图片'),
        ('video', '视频'),
        ('file', '文件'),
        ('audio', '语音'),
        ('card', '卡片'),
        ('system', '系统消息'),
        ('quick_reply', '快捷回复'),
        ('transfer', '转接消息'),
    ]
    SENDER_TYPES = [('user', '用户'), ('ai', 'AI助手'), ('system', '系统')]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender_id = models.CharField('发送者ID', max_length=64, null=True, blank=True)
    receiver_id = models.CharField('接收者ID', max_length=64, null=True, blank=True)
    sender_type = models.CharField('发送者类型', max_length=10, choices=SENDER_TYPES, default='user')
    msg_type = models.CharField('消息类型', max_length=15, choices=MSG_TYPES, default='text')
    content = models.TextField('消息内容')
    reply_to = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True)
    is_deleted = models.BooleanField('是否撤回', default=False)
    is_read = models.BooleanField('接收方是否已读', default=False)
    status = models.CharField('消息状态', max_length=10, default='sent', choices=[('sending', '发送中'), ('sent', '已发送'), ('read', '已读'), ('failed', '失败')])
    seq = models.IntegerField('消息序号（保证会话内顺序）', default=0)
    client_msg_id = models.CharField('客户端消息ID（用于去重）', max_length=64, blank=True, null=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'im_messages'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['room', '-created_at']),
            models.Index(fields=['sender_id', '-created_at']),
            models.Index(fields=['room', 'seq']),
        ]


class Contact(models.Model):
    """用户之间的联系人关系（好友/临时/拉黑）"""
    RELATION_TYPES = [
        ('stranger', '陌生人'),
        ('temporary', '临时会话'),
        ('friend', '好友'),
        ('blocked', '已拉黑'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.CharField('用户ID', max_length=64)
    target_user_id = models.CharField('对方用户ID', max_length=64)
    relation_type = models.CharField('关系类型', max_length=10, choices=RELATION_TYPES, default='stranger')
    remark = models.CharField('备注名', max_length=50, blank=True, null=True)
    is_pinned = models.BooleanField('是否置顶', default=False)
    allow_temporary = models.BooleanField('允许临时会话', default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'im_contacts'
        unique_together = [['user_id', 'target_user_id']]
        indexes = [
            models.Index(fields=['user_id', 'relation_type']),
            models.Index(fields=['target_user_id', 'relation_type']),
        ]


class FriendRequest(models.Model):
    """好友请求记录"""
    STATUS_CHOICES = [
        ('pending', '待处理'),
        ('accepted', '已接受'),
        ('rejected', '已拒绝'),
        ('expired', '已过期'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    from_user_id = models.CharField('发起方用户ID', max_length=64)
    to_user_id = models.CharField('接收方用户ID', max_length=64)
    message = models.CharField('验证消息', max_length=200, blank=True, null=True)
    status = models.CharField('状态', max_length=10, choices=STATUS_CHOICES, default='pending')

    created_at = models.DateTimeField(auto_now_add=True)
    handled_at = models.DateTimeField('处理时间', null=True, blank=True)

    class Meta:
        db_table = 'im_friend_requests'
        indexes = [
            models.Index(fields=['to_user_id', 'status']),
            models.Index(fields=['from_user_id', 'status']),
        ]
