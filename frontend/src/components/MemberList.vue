<template>
  <div class="w-64 bg-white border-l flex flex-col h-full">
    <!-- Header -->
    <div class="p-4 border-b">
      <h3 class="font-semibold text-gray-800">成员列表</h3>
    </div>

    <!-- Members -->
    <div class="flex-1 overflow-y-auto p-3">
      <div v-if="!currentGroup" class="text-center text-gray-400 py-8">
        选择群组查看成员
      </div>

      <div v-else>
        <!-- Meeting Info -->
        <div v-if="currentGroup.mode === 'meeting'" class="mb-4 p-3 bg-purple-50 border border-purple-200 rounded">
          <div class="text-sm font-medium text-purple-800">会议模式</div>
          <div class="text-xs text-purple-600 mt-1">主持: {{ currentGroup.host_agent }}</div>
          <div v-if="meetingState?.currentSpeaker" class="text-xs text-green-600 mt-1 flex items-center gap-1">
            <span class="w-1.5 h-1.5 bg-green-500 rounded-full animate-pulse"></span>
            发言中: {{ meetingState.currentSpeaker }}
          </div>
        </div>

        <!-- Member List -->
        <div class="space-y-2">
          <div
            v-for="member in currentGroup.members"
            :key="member"
            class="flex items-center gap-3 p-2 rounded hover:bg-gray-50"
          >
            <!-- Status Indicator -->
            <div
              :class="[
                'w-2 h-2 rounded-full',
                getStatusColor(member)
              ]"
            ></div>

            <!-- Member Info -->
            <div class="flex-1 min-w-0">
              <div class="font-medium text-sm text-gray-700 truncate">{{ member }}</div>
              <div class="text-xs text-gray-400">
                {{ getStatusText(member) }}
              </div>
            </div>

            <!-- Host Badge -->
            <span
              v-if="member === currentGroup.host_agent"
              class="px-2 py-0.5 bg-purple-100 text-purple-700 text-xs rounded"
            >
              主持
            </span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useGroupsStore } from '@/stores/groups'
import { useChatStore } from '@/stores/chat'
import { useProfilesStore } from '@/stores/profiles'

const groupsStore = useGroupsStore()
const chatStore = useChatStore()
const profilesStore = useProfilesStore()

const currentGroup = computed(() => groupsStore.currentGroup)
const meetingState = computed(() => {
  if (!currentGroup.value) return null
  return chatStore.getMeetingState(currentGroup.value.id)
})

onMounted(() => {
  profilesStore.fetchProfiles()
})

function getAgentRunningStatus(member: string): boolean {
  const profile = profilesStore.profiles.find(p => p.name === member)
  return profile?.is_running ?? false
}

function getStatusColor(member: string): string {
  if (!currentGroup.value) return 'bg-gray-400'

  const isRunning = getAgentRunningStatus(member)
  if (!isRunning) return 'bg-red-400'

  const status = chatStore.getAgentStatus(currentGroup.value.id, member)

  switch (status) {
    case 'typing':
    case 'speaking':
      return 'bg-green-500 animate-pulse'
    case 'idle':
      return 'bg-gray-400'
    default:
      return 'bg-gray-400'
  }
}

function getStatusText(member: string): string {
  if (!currentGroup.value) return ''

  const isRunning = getAgentRunningStatus(member)
  if (!isRunning) return '离线'

  const status = chatStore.getAgentStatus(currentGroup.value.id, member)

  switch (status) {
    case 'typing':
      return '正在输入...'
    case 'speaking':
      return '发言中...'
    case 'idle':
      return '在线'
    default:
      return '在线'
  }
}
</script>
