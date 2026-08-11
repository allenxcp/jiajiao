<template>
  <el-container class="layout">
    <el-aside width="220px">
      <div class="logo">家教平台管理</div>
      <el-menu router :default-active="$route.path" background-color="#1A1A2E" text-color="#fff" active-text-color="#FF6B35">
        <el-menu-item index="/"><el-icon><DataAnalysis /></el-icon>仪表盘</el-menu-item>
        <el-menu-item index="/users"><el-icon><User /></el-icon>用户管理</el-menu-item>
        <el-menu-item index="/teachers"><el-icon><School /></el-icon>教师审核</el-menu-item>
        <el-menu-item index="/demands"><el-icon><Tickets /></el-icon>需求审核</el-menu-item>
        <el-menu-item index="/orders"><el-icon><Document /></el-icon>订单管理</el-menu-item>
        <el-menu-item index="/appointments"><el-icon><Calendar /></el-icon>预约管理</el-menu-item>
        <el-menu-item index="/reviews"><el-icon><ChatLineSquare /></el-icon>评价管理</el-menu-item>
        <el-menu-item index="/settlements"><el-icon><Money /></el-icon>结算提现</el-menu-item>
         <el-menu-item index="/announcements"><el-icon><Notification /></el-icon>公告管理</el-menu-item>
        <el-menu-item index="/logs"><el-icon><List /></el-icon>操作日志</el-menu-item>
        <el-menu-item index="/feedback"><el-icon><ChatLineSquare /></el-icon>意见反馈</el-menu-item>
        <el-menu-item index="/config"><el-icon><Setting /></el-icon>系统配置</el-menu-item>
        <el-menu-item index="/sms-stats"><el-icon><Message /></el-icon>短信统计</el-menu-item>
        <el-menu-item index="/backup"><el-icon><Upload /></el-icon>备份升级</el-menu-item>

        <el-sub-menu index="im">
          <template #title><el-icon><ChatDotRound /></el-icon>IM 管理</template>
          <el-menu-item index="/im/dashboard"><el-icon><DataAnalysis /></el-icon>IM仪表盘</el-menu-item>
          <el-menu-item index="/im/rooms"><el-icon><ChatLineRound /></el-icon>会话管理</el-menu-item>
          <el-menu-item index="/im/messages"><el-icon><ChatDotSquare /></el-icon>消息管理</el-menu-item>
          <el-menu-item index="/im/reports"><el-icon><Warning /></el-icon>举报处理</el-menu-item>
          <el-menu-item index="/im/knowledge"><el-icon><MagicStick /></el-icon>AI 知识库</el-menu-item>
          <el-menu-item index="/im/files"><el-icon><Folder /></el-icon>文件管理</el-menu-item>
          <el-menu-item index="/im/sensitive-words"><el-icon><Filter /></el-icon>敏感词管理</el-menu-item>
          <el-menu-item index="/im/config"><el-icon><Tools /></el-icon>系统配置</el-menu-item>
        </el-sub-menu>
      </el-menu>
    </el-aside>
    <el-main>
      <router-view />
    </el-main>
  </el-container>
</template>

<script setup lang="ts">
import { DataAnalysis, User, School, Tickets, Document, Calendar, ChatLineSquare, Money, Notification, List, Setting, Upload, Message, ChatDotRound, ChatLineRound, ChatDotSquare, Warning, MagicStick, Folder, Filter, Tools } from '@element-plus/icons-vue'
</script>

<style>
* { margin: 0; padding: 0; }
html { overflow-y: scroll; }
.layout { height: 100vh; }
.el-aside { background: #1A1A2E; overflow-y: auto; }
.logo { color: #FF6B35; font-size: 18px; font-weight: 700; padding: 20px; text-align: center; border-bottom: 1px solid rgba(255,255,255,0.1); }
.el-main { background: #F5F6FA; }

/* 表格列宽拖拽：右侧 8px 热区 + 自定义精致光标 */
.el-table--border th.el-table__cell {
  position: relative;
}
.el-table--border th.el-table__cell::after {
  content: '';
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  width: 8px;
  cursor: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='20' height='20' viewBox='0 0 20 20'><path d='M3 10L7 6V14Z' fill='%23409EFF'/><path d='M17 10L13 6V14Z' fill='%23409EFF'/><line x1='8' y1='4' x2='8' y2='16' stroke='%23409EFF' stroke-width='1.5'/><line x1='12' y1='4' x2='12' y2='16' stroke='%23409EFF' stroke-width='1.5'/></svg>") 10 10, col-resize;
}
</style>
