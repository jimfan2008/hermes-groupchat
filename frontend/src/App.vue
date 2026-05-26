<script setup lang="ts">
import { onMounted, computed } from 'vue'
import Sidebar from './components/Sidebar.vue'
import ChatArea from './components/ChatArea.vue'
import MemberList from './components/MemberList.vue'
import { useWebSocket } from './composables/useWebSocket'
import { useChatStore } from './stores/chat'
import { useGroupsStore } from './stores/groups'
import { useTasksStore } from './stores/tasks'
import { useProfilesStore } from './stores/profiles'

const ws = useWebSocket()
const chatStore = useChatStore()
const groupsStore = useGroupsStore()
const tasksStore = useTasksStore()
const profilesStore = useProfilesStore()

const currentGroupId = computed(() => groupsStore.currentGroupId)

onMounted(() => {
  profilesStore.fetchProfiles()

  // 监听 WebSocket 消息
  ws.on('message_new', (data) => {
    console.log('Received message_new:', data)
    if (data.message) {
      chatStore.addMessage(data.message.group_id, data.message)
    }
  })

  ws.on('message_chunk', (data) => {
    console.log('Received message_chunk:', data)
    if (data.profile_name && data.content) {
      const groupId = data.group_id || currentGroupId.value || ''
      chatStore.updateStreamingMessage(groupId, data.profile_name, data.content, data.message_id)
    }
  })

  ws.on('message_start', (data) => {
    console.log('Received message_start:', data)
    if (data.profile_name && data.message_id) {
      const groupId = data.group_id || currentGroupId.value || ''
      chatStore.startStreamingMessage(groupId, data.profile_name, data.message_id)
    }
  })

  ws.on('message_complete', (data) => {
    console.log('Received message_complete:', data)
    if (data.profile_name) {
      const groupId = data.group_id || currentGroupId.value || ''
      chatStore.finalizeStreamingMessage(groupId, data.profile_name, data.message_id)
    }
  })

  ws.on('agent_status', (data) => {
    console.log('Received agent_status:', data)
    if (data.profile_name && data.status) {
      const groupId = data.group_id || currentGroupId.value || ''
      chatStore.setAgentStatus(groupId, data.profile_name, data.status)

      // 更新会议当前发言人
      if (data.status === 'speaking') {
        chatStore.setMeetingCurrentSpeaker(groupId, data.profile_name)
      } else if (data.status === 'idle') {
        const meeting = chatStore.getMeetingState(groupId)
        if (meeting && meeting.currentSpeaker === data.profile_name) {
          chatStore.setMeetingCurrentSpeaker(groupId, null)
        }
      }
    }
  })

  ws.on('agent_error', (data) => {
    console.error('Agent error:', data)
  })

  ws.on('subscribed', (data) => {
    console.log('Subscribed to group:', data)
  })

  // ====== 会议相关事件 ======

  ws.on('meeting_started', (data) => {
    console.log('Meeting started:', data)
    const groupId = data.group_id
    if (groupId) {
      chatStore.startMeeting(groupId, data.topic, data.host_agent, data.participants || [])
      // 更新群组模式
      const group = groupsStore.groups.find(g => g.id === groupId)
      if (group) {
        group.mode = 'meeting'
        group.host_agent = data.host_agent
      }
    }
  })

  ws.on('meeting_phase', (data) => {
    console.log('Meeting phase:', data)
    const groupId = data.group_id
    if (groupId && data.phase) {
      chatStore.setMeetingPhase(groupId, data.phase)
    }
  })

  ws.on('meeting_agenda', (data) => {
    console.log('Meeting agenda:', data)
    const groupId = data.group_id
    if (groupId && data.agenda) {
      chatStore.setMeetingAgenda(groupId, data.agenda)
      chatStore.setMeetingPhase(groupId, 'discussing')
    }
  })

  ws.on('meeting_agenda_item', (data) => {
    console.log('Meeting agenda item:', data)
    const groupId = data.group_id
    if (groupId && data.data) {
      chatStore.setMeetingAgendaIndex(groupId, data.data.index ?? 0)
    }
  })

  ws.on('meeting_grant_speak', (data) => {
    console.log('Meeting grant speak:', data)
    const groupId = data.group_id
    if (groupId && data.speaker) {
      chatStore.setMeetingCurrentSpeaker(groupId, data.speaker)
    }
  })

  ws.on('meeting_minutes', (data) => {
    console.log('Meeting minutes:', data)
    const groupId = data.group_id
    if (groupId && data.minutes && typeof data.minutes === 'string') {
      try {
        // data.minutes 是 coordinator.py 中 json.dumps() 的 JSON 字符串
        const parsed = JSON.parse(data.minutes)
        const minutesText = parsed.minutes || data.minutes
        chatStore.setMeetingMinutes(groupId, minutesText)
        chatStore.setMeetingPhase(groupId, 'completed')

        // 提取结构化数据（决议、待办、风险、遗留问题）
        if (parsed.decisions || parsed.todos || parsed.risks || parsed.open_issues) {
          tasksStore.addMeetingOutcome(groupId, {
            id: parsed.id || `outcome-${Date.now()}`,
            meeting_topic: chatStore.getMeetingState(groupId)?.topic || '',
            decisions: parsed.decisions || [],
            todos: parsed.todos || [],
            risks: parsed.risks || [],
            open_issues: parsed.open_issues || [],
          })
        }
      } catch {
        // minutes 是纯文本（非JSON格式），直接使用
        chatStore.setMeetingMinutes(groupId, data.minutes)
        chatStore.setMeetingPhase(groupId, 'completed')
      }
    }
  })

  ws.on('meeting_stopped', (data) => {
    console.log('Meeting stopped:', data)
    const groupId = data.group_id
    if (groupId) {
      chatStore.endMeeting(groupId)
      // 更新群组模式
      const group = groupsStore.groups.find(g => g.id === groupId)
      if (group) {
        group.mode = 'discussion'
        group.host_agent = undefined
      }
    }
  })

  // ====== 会议结果与待办任务事件 ======

  ws.on('meeting_outcome_saved', (data) => {
    console.log('Meeting outcome saved:', data)
    if (data.meeting_outcome) {
      tasksStore.addMeetingOutcome(data.group_id, data.meeting_outcome)
    }
  })

  ws.on('task_created', (data) => {
    console.log('Task created:', data)
    if (data.task) {
      tasksStore.addTask(data.group_id, data.task)
    }
  })
})
</script>

<template>
  <div class="flex h-screen bg-gray-100">
    <Sidebar />
    <ChatArea />
    <MemberList />
  </div>
</template>

<style>
/* Tailwind CSS handles all styling */
</style>
