<template>
  <div class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
    <div class="bg-gray-800 rounded-lg shadow-xl w-full max-w-md p-6">
      <div class="flex items-center justify-between mb-4">
        <h2 class="text-xl font-semibold text-white">开始会议</h2>
        <button @click="$emit('close')" class="text-gray-400 hover:text-white">
          <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      <form @submit.prevent="handleSubmit">
        <!-- Type -->
        <div class="mb-4">
          <label class="block text-sm font-medium text-gray-300 mb-2">会议类型</label>
          <select
            v-model="form.meetingType"
            class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white focus:outline-none focus:border-blue-500"
          >
            <option value="requirement_review">需求评审会</option>
            <option value="tech_solution">技术方案讨论会</option>
            <option value="daily_standup">每日站会 / 进度同步会</option>
            <option value="incident_postmortem">故障复盘会</option>
          </select>
        </div>

        <!-- Topic -->
        <div class="mb-4">
          <label class="block text-sm font-medium text-gray-300 mb-2">讨论议题</label>
          <input
            v-model="form.topic"
            type="text"
            required
            class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white focus:outline-none focus:border-blue-500"
            placeholder="输入讨论议题"
          />
        </div>

        <!-- Host Agent -->
        <div class="mb-6">
          <label class="block text-sm font-medium text-gray-300 mb-2">主持 Agent</label>
          <select
            v-model="form.hostAgent"
            required
            class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white focus:outline-none focus:border-blue-500"
          >
            <option value="">选择主持 agent</option>
            <option v-for="member in members" :key="member" :value="member">
              {{ member }}
            </option>
          </select>
        </div>

        <div class="mb-4">
          <label class="block text-sm font-medium text-gray-300 mb-2">预计时长（分钟）</label>
          <input
            v-model.number="form.durationMinutes"
            type="number"
            min="10"
            max="180"
            class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white focus:outline-none focus:border-blue-500"
          />
        </div>

        <div class="mb-6">
          <label class="block text-sm font-medium text-gray-300 mb-2">会前物料（可选）</label>
          <textarea
            v-model="form.preMaterials"
            rows="2"
            class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white focus:outline-none focus:border-blue-500"
            placeholder="PRD/原型/方案/接口/bug列表链接等（可多行）"
          ></textarea>
        </div>

        <!-- Buttons -->
        <div class="flex gap-3 justify-end">
          <button
            type="button"
            @click="$emit('close')"
            class="px-4 py-2 text-gray-300 hover:text-white transition-colors"
          >
            取消
          </button>
          <button
            type="submit"
            :disabled="!form.topic || !form.hostAgent"
            class="px-4 py-2 bg-purple-600 text-white rounded hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            开始会议
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

const props = defineProps<{
  groupId: string
  members: string[]
}>()

const emit = defineEmits<{
  close: []
  start: [data: { topic: string; hostAgent: string; meetingType: string; durationMinutes: number; preMaterials: string }]
}>()

const form = ref({
  meetingType: 'tech_solution',
  topic: '',
  hostAgent: '',
  durationMinutes: 45,
  preMaterials: '',
})

function handleSubmit() {
  if (!form.value.topic || !form.value.hostAgent) return

  emit('start', {
    topic: form.value.topic,
    hostAgent: form.value.hostAgent,
    meetingType: form.value.meetingType,
    durationMinutes: form.value.durationMinutes,
    preMaterials: form.value.preMaterials,
  })
}
</script>
