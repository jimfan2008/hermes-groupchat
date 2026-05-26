<template>
  <div v-if="message.role === 'system'" class="flex justify-center my-2">
    <!-- System message -->
    <div class="bg-gray-100 text-gray-500 text-xs px-3 py-1 rounded-full">
      {{ message.content }}
    </div>
  </div>
  <div v-else :class="['flex gap-3', message.sender === 'user' ? 'flex-row-reverse' : '']">
    <!-- Avatar -->
    <div
      :class="[
        'w-10 h-10 rounded-full flex items-center justify-center text-white font-semibold text-sm flex-shrink-0',
        message.sender === 'user' ? 'bg-blue-600' : getAgentColor(message.sender),
        isCurrentSpeaker ? 'ring-2 ring-purple-400 ring-offset-2' : ''
      ]"
    >
      {{ message.sender === 'user' ? 'U' : message.sender.charAt(0).toUpperCase() }}
    </div>

    <!-- Message Content -->
    <div :class="['max-w-[70%]', message.sender === 'user' ? 'text-right' : '']">
      <!-- Sender Name -->
      <div class="flex items-center gap-2 mb-1" :class="message.sender === 'user' ? 'justify-end' : ''">
        <span class="font-medium text-sm text-gray-700">{{ message.sender }}</span>
        <span v-if="isCurrentSpeaker" class="text-xs text-purple-500 font-medium">[发言中]</span>
        <span class="text-xs text-gray-400">{{ formatTime(message.timestamp) }}</span>
        <span v-if="agentStatus === 'typing'" class="text-xs text-purple-500 animate-pulse">正在输入...</span>
        <span v-if="agentStatus === 'speaking'" class="text-xs text-green-500 animate-pulse">发言中...</span>
      </div>

      <!-- Message Bubble -->
      <div
        :class="[
          'px-4 py-2 rounded-lg inline-block text-left',
          message.sender === 'user'
            ? 'bg-blue-600 text-white'
            : isCurrentSpeaker
              ? 'bg-purple-50 border-2 border-purple-200 text-gray-800'
              : 'bg-white border border-gray-200 text-gray-800'
        ]"
      >
        <div class="markdown-content whitespace-pre-wrap break-words" v-html="renderedContent"></div>
        <span v-if="message.is_streaming" class="inline-block w-2 h-4 bg-gray-400 ml-1 animate-pulse"></span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { marked } from 'marked'
import type { Message } from '@/types'

const props = defineProps<{
  message: Message
  agentStatus?: string
  isCurrentSpeaker?: boolean
}>()

const renderedContent = computed(() => {
  return marked(props.message.content, { breaks: true })
})

// 为不同 agent 生成一致的颜色
const colorMap: Record<string, string> = {}
const colors = [
  'bg-purple-600',
  'bg-green-600',
  'bg-yellow-600',
  'bg-red-600',
  'bg-indigo-600',
  'bg-pink-600',
  'bg-teal-600',
  'bg-orange-600',
]

function getAgentColor(name: string): string {
  if (!colorMap[name]) {
    const index = Object.keys(colorMap).length % colors.length
    colorMap[name] = colors[index]
  }
  return colorMap[name]
}

function formatTime(timestamp: string): string {
  const date = new Date(timestamp)
  return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}
</script>
