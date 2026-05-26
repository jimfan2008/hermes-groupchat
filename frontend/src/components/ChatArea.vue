<template>
  <div class="flex-1 flex flex-col h-full bg-gray-50">
    <!-- Header -->
    <div v-if="currentGroup" class="bg-white border-b px-4 py-3 flex items-center justify-between">
      <div>
        <h2 class="text-lg font-semibold text-gray-800">{{ currentGroup.name }}</h2>
        <p v-if="currentGroup.description" class="text-sm text-gray-500">{{ currentGroup.description }}</p>
      </div>
      <div class="flex items-center gap-2">
        <span class="text-sm text-gray-500">{{ currentGroup.members.length }} 成员</span>
        <button
          v-if="currentGroup.mode === 'discussion'"
          @click="showMeetingModal = true"
          class="px-3 py-1 bg-purple-600 text-white text-sm rounded hover:bg-purple-700 transition-colors"
        >
          开始会议
        </button>
        <button
          v-if="currentGroup.mode === 'meeting'"
          @click="handleStopMeeting"
          class="px-3 py-1 bg-red-600 text-white text-sm rounded hover:bg-red-700 transition-colors"
        >
          结束会议
        </button>
      </div>
    </div>

    <!-- Meeting Status Bar -->
    <div v-if="currentGroup && meetingState?.isActive" class="bg-purple-50 border-b border-purple-200 px-4 py-2">
      <div class="flex items-center justify-between">
        <div class="flex items-center gap-2">
          <span class="w-2 h-2 bg-red-500 rounded-full animate-pulse"></span>
          <span class="text-sm font-medium text-purple-800">会议进行中</span>
          <span class="text-sm text-purple-600">| 议题: {{ meetingState.topic }}</span>
          <span class="text-sm text-purple-600">| 主持: {{ meetingState.hostAgent }}</span>
        </div>
        <div class="flex items-center gap-2">
          <span v-if="meetingState.currentPhase === 'agenda_planning'" class="text-xs bg-yellow-100 text-yellow-800 px-2 py-0.5 rounded">
            制订议程中
          </span>
          <span v-else-if="meetingState.currentPhase === 'discussing'" class="text-xs bg-blue-100 text-blue-800 px-2 py-0.5 rounded">
            讨论中 ({{ meetingState.currentAgendaIndex + 1 }}/{{ meetingState.agenda.length }})
          </span>
          <span v-else-if="meetingState.currentPhase === 'summarizing'" class="text-xs bg-green-100 text-green-800 px-2 py-0.5 rounded">
            总结中
          </span>
          <span v-else-if="meetingState.currentPhase === 'completed'" class="text-xs bg-gray-100 text-gray-800 px-2 py-0.5 rounded">
            已完成
          </span>
        </div>
      </div>

      <!-- Current Speaker -->
      <div v-if="meetingState.currentSpeaker" class="mt-1 flex items-center gap-1">
        <svg class="w-3 h-3 text-purple-600" fill="currentColor" viewBox="0 0 20 20">
          <path d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-6-3a2 2 0 11-4 0 2 2 0 014 0zm-2 4a5 5 0 00-4.546 2.916A5.986 5.986 0 0010 16a5.986 5.986 0 004.546-2.084A5 5 0 0010 11z" />
        </svg>
        <span class="text-xs text-purple-700">当前发言: {{ meetingState.currentSpeaker }}</span>
      </div>

      <!-- Agenda Overview (collapsed) -->
      <div v-if="meetingState.agenda.length > 0" class="mt-2">
        <button @click="showAgenda = !showAgenda" class="text-xs text-purple-600 hover:text-purple-800 flex items-center gap-1">
          <svg :class="{'rotate-90': showAgenda}" class="w-3 h-3 transition-transform" fill="currentColor" viewBox="0 0 20 20">
            <path fill-rule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clip-rule="evenodd" />
          </svg>
          查看议程 ({{ meetingState.agenda.length }} 项)
        </button>
        <div v-if="showAgenda" class="mt-1 space-y-1">
          <div
            v-for="(item, idx) in meetingState.agenda"
            :key="idx"
            :class="[
              'text-xs px-2 py-1 rounded',
              idx === meetingState.currentAgendaIndex ? 'bg-purple-200 text-purple-900 font-medium' :
              idx < meetingState.currentAgendaIndex ? 'bg-gray-100 text-gray-500 line-through' :
              'bg-white text-gray-700'
            ]"
          >
            {{ idx + 1 }}. {{ item.title }}
            <span class="text-gray-400 ml-1">({{ item.speakers.join(', ') }})</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Meeting Outcomes Section (collapsible) -->
    <div v-if="currentGroup && meetingState?.currentPhase === 'completed' && meetingOutcomes.length > 0" class="px-4 pt-4">
      <div class="border rounded-lg bg-white shadow-sm overflow-hidden">
        <button
          @click="showOutcomes = !showOutcomes"
          class="w-full bg-purple-50 px-4 py-2 flex items-center justify-between hover:bg-purple-100 transition-colors"
        >
          <h3 class="text-sm font-semibold text-purple-800 flex items-center gap-2">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
            </svg>
            会议结果
            <span class="bg-purple-200 text-purple-800 text-xs px-2 py-0.5 rounded-full">{{ meetingOutcomes.length }} 项</span>
          </h3>
          <svg
            :class="{'rotate-90': showOutcomes}"
            class="w-4 h-4 text-purple-600 transition-transform"
            fill="currentColor"
            viewBox="0 0 20 20"
          >
            <path fill-rule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clip-rule="evenodd" />
          </svg>
        </button>
        <div v-if="showOutcomes" class="p-3 space-y-3">
          <MeetingOutcomePanel
            v-for="outcome in meetingOutcomes"
            :key="outcome.id"
            :outcome="outcome"
          />
          <TaskList
            v-if="groupTasks.length > 0"
            :tasks="groupTasks"
            :collapsible="true"
            @update-status="handleTaskStatusUpdate"
          />
        </div>
      </div>
    </div>

    <!-- Task List (standalone, outside of meeting) -->
    <div v-if="currentGroup && currentGroup.mode !== 'meeting' && groupTasks.length > 0" class="px-4 pt-4">
      <TaskList
        :tasks="groupTasks"
        :collapsible="true"
        @update-status="handleTaskStatusUpdate"
      />
    </div>

    <!-- Empty State -->
    <div v-if="!currentGroup" class="flex-1 flex items-center justify-center">
      <div class="text-center text-gray-400">
        <svg class="w-16 h-16 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
        </svg>
        <p class="text-lg">选择一个群组开始聊天</p>
      </div>
    </div>

    <!-- Messages -->
    <div v-else ref="messagesContainer" class="flex-1 overflow-y-auto p-4 space-y-4">
      <MessageItem
        v-for="message in chatStore.getMessages(currentGroup.id)"
        :key="message.id"
        :message="message"
        :agent-status="chatStore.getAgentStatus(currentGroup.id, message.sender)"
        :is-current-speaker="meetingState?.currentSpeaker === message.sender"
      />
    </div>

    <!-- Input Area -->
    <div v-if="currentGroup" class="bg-white border-t p-4 relative">
      <!-- Meeting mode input restriction notice -->
      <div v-if="currentGroup.mode === 'meeting'" class="mb-2 text-xs text-purple-600 bg-purple-50 px-3 py-1 rounded flex items-center gap-2">
        <span class="w-2 h-2 bg-green-500 rounded-full"></span>
        会议进行中 — 你可以在此与主持人互动：下达指令、建议调整议程、或发表意见。主持人会实时处理。
      </div>

      <!-- @ Mention Suggestions -->
      <div v-if="showMentions && mentionCandidates.length > 0" class="absolute bottom-full left-4 mb-2 bg-white border rounded-lg shadow-lg max-h-48 overflow-y-auto">
        <button
          v-for="member in mentionCandidates"
          :key="member"
          @click="selectMention(member)"
          class="w-full text-left px-4 py-2 hover:bg-blue-50 transition-colors"
        >
          @{{ member }}
        </button>
      </div>
      
      <div class="flex gap-2">
        <input
          ref="messageInput"
          v-model="inputMessage"
          @keyup.enter="handleSendMessage"
          @input="handleInput"
          type="text"
          :placeholder="currentGroup.mode === 'meeting' ? '输入指令与主持人互动（如：增加自由辩论环节、建议调整议程等）...' : '输入消息... 使用 @ 提及成员'"
          :disabled="sending"
          class="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:border-blue-500 disabled:opacity-50"
        />
        <button
          @click="handleSendMessage"
          :disabled="!inputMessage.trim() || sending"
          class="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {{ sending ? '发送中...' : (currentGroup.mode === 'meeting' ? '发送指令' : '发送') }}
        </button>
      </div>
    </div>
  </div>

  <!-- Meeting Modal -->
  <MeetingControls
    v-if="showMeetingModal && currentGroup"
    :group-id="currentGroup.id"
    :members="currentGroup.members"
    @close="showMeetingModal = false"
    @start="handleStartMeeting"
  />
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick } from 'vue'
import { useGroupsStore } from '@/stores/groups'
import { useChatStore } from '@/stores/chat'
import { useTasksStore } from '@/stores/tasks'
import { useWebSocket } from '@/composables/useWebSocket'
import MessageItem from './MessageItem.vue'
import MeetingControls from './MeetingControls.vue'
import MeetingOutcomePanel from './MeetingOutcomePanel.vue'
import TaskList from './TaskList.vue'

const groupsStore = useGroupsStore()
const chatStore = useChatStore()
const tasksStore = useTasksStore()
const { sendMessage, sendIntervention, startMeeting, stopMeeting } = useWebSocket()

const inputMessage = ref('')
const sending = ref(false)
const showMeetingModal = ref(false)
const showMentions = ref(false)
const showAgenda = ref(true)
const showOutcomes = ref(false)
const mentionCandidates = ref<string[]>([])
const messagesContainer = ref<HTMLElement | null>(null)
const messageInput = ref<HTMLInputElement | null>(null)

const currentGroup = computed(() => groupsStore.currentGroup)
const meetingState = computed(() => {
  if (!currentGroup.value) return null
  return chatStore.getMeetingState(currentGroup.value.id)
})
const meetingOutcomes = computed(() => {
  if (!currentGroup.value) return []
  return tasksStore.getMeetingOutcomes(currentGroup.value.id)
})
const groupTasks = computed(() => {
  if (!currentGroup.value) return []
  return tasksStore.getTasks(currentGroup.value.id)
})

// 自动滚动到底部
watch(
  () => currentGroup.value ? chatStore.getMessages(currentGroup.value.id).length : 0,
  () => {
    nextTick(() => {
      if (messagesContainer.value) {
        messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
      }
    })
  }
)

function handleInput() {
  // 检测@提及
  const text = inputMessage.value
  const lastAtIndex = text.lastIndexOf('@')
  
  if (lastAtIndex !== -1 && lastAtIndex === text.length - 1 || 
      (lastAtIndex !== -1 && !text.slice(lastAtIndex + 1).includes(' '))) {
    const query = text.slice(lastAtIndex + 1).toLowerCase()
    mentionCandidates.value = currentGroup.value?.members.filter(m => 
      m.toLowerCase().includes(query)
    ) || []
    showMentions.value = mentionCandidates.value.length > 0
  } else {
    showMentions.value = false
    mentionCandidates.value = []
  }
}

function selectMention(member: string) {
  const text = inputMessage.value
  const lastAtIndex = text.lastIndexOf('@')
  if (lastAtIndex !== -1) {
    inputMessage.value = text.slice(0, lastAtIndex + 1) + member + ' '
  }
  showMentions.value = false
  nextTick(() => {
    messageInput.value?.focus()
  })
}

async function handleSendMessage() {
  if (!inputMessage.value.trim() || !currentGroup.value || sending.value) return

  const content = inputMessage.value
  const groupId = currentGroup.value.id

  inputMessage.value = ''
  sending.value = true

  try {
    if (currentGroup.value.mode === 'meeting') {
      sendIntervention(groupId, content)
    } else {
      sendMessage(groupId, content)
    }
  } finally {
    sending.value = false
  }
}

function handleStartMeeting(data: { topic: string; hostAgent: string; meetingType: string; durationMinutes: number; preMaterials: string }) {
  if (!currentGroup.value) return

  startMeeting(currentGroup.value.id, data.topic, data.hostAgent, {
    meetingType: data.meetingType,
    durationMinutes: data.durationMinutes,
    preMaterials: data.preMaterials,
  })
  showMeetingModal.value = false
}

function handleStopMeeting() {
  if (!currentGroup.value) return

  stopMeeting(currentGroup.value.id)
}

async function handleTaskStatusUpdate(taskId: string, status: string) {
  try {
    const response = await fetch(`/api/groups/tasks/${taskId}/status?status=${status}`, {
      method: 'PUT',
    })
    if (response.ok) {
      tasksStore.updateTaskStatus(taskId, status)
    }
  } catch (e) {
    console.error('Failed to update task status:', e)
  }
}

// 加载群组的消息记录、会议结果和任务
watch(currentGroup, async (group, oldGroup) => {
  if (group) {
    await Promise.all([
      chatStore.fetchMessages(group.id),
      tasksStore.fetchMeetingOutcomes(group.id),
      tasksStore.fetchTasks(group.id),
    ])
  } else if (oldGroup) {
    // 切换群组时不清除旧消息，保留历史
  }
}, { immediate: true })
</script>
