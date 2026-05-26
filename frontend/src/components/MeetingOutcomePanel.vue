<template>
  <div class="border rounded-lg bg-white shadow-sm overflow-hidden">
    <div class="bg-purple-50 px-4 py-2 flex items-center justify-between">
      <h3 class="text-sm font-semibold text-purple-800 flex items-center gap-2">
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
        </svg>
        会议结果 - {{ outcome.meeting_topic }}
      </h3>
      <span class="text-xs text-gray-400">{{ new Date().toLocaleDateString() }}</span>
    </div>

    <div class="p-3 space-y-3 text-sm">
      <!-- 决议结论 -->
      <div v-if="outcome.decisions && outcome.decisions.length > 0">
        <h4 class="font-medium text-gray-700 mb-1 flex items-center gap-1">
          <svg class="w-3.5 h-3.5 text-green-600" fill="currentColor" viewBox="0 0 20 20">
            <path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd" />
          </svg>
          决议结论
        </h4>
        <ul class="space-y-1">
          <li v-for="(d, i) in outcome.decisions" :key="i" class="text-gray-600 pl-5">
            <span class="text-gray-500 mr-1">{{ i + 1 }}.</span>
            {{ d.description }}
            <span v-if="d.owner" class="text-xs text-purple-600 ml-1">(Owner: {{ d.owner }})</span>
          </li>
        </ul>
      </div>

      <!-- 待办任务 -->
      <div v-if="outcome.todos && outcome.todos.length > 0">
        <h4 class="font-medium text-gray-700 mb-1 flex items-center gap-1">
          <svg class="w-3.5 h-3.5 text-blue-600" fill="currentColor" viewBox="0 0 20 20">
            <path d="M9 2a1 1 0 000 2h2a1 1 0 100-2H9z" />
            <path fill-rule="evenodd" d="M4 5a2 2 0 012-2 3 3 0 003 3h2a3 3 0 003-3 2 2 0 012 2v11a2 2 0 01-2 2H6a2 2 0 01-2-2V5zm3 4a1 1 0 000 2h.01a1 1 0 100-2H7zm3 0a1 1 0 000 2h3a1 1 0 100-2h-3zm-3 4a1 1 0 100 2h.01a1 1 0 100-2H7zm3 0a1 1 0 100 2h3a1 1 0 100-2h-3z" clip-rule="evenodd" />
          </svg>
          待办任务
        </h4>
        <ul class="space-y-1">
          <li v-for="(t, i) in outcome.todos" :key="i" class="text-gray-600 pl-5">
            <span class="text-gray-500 mr-1">{{ i + 1 }}.</span>
            {{ t.description }}
            <span v-if="t.assignee" class="text-xs bg-blue-100 text-blue-700 px-1.5 py-0.5 rounded ml-1">{{ t.assignee }}</span>
            <span v-if="t.deadline" class="text-xs text-orange-600 ml-1">截止: {{ t.deadline }}</span>
          </li>
        </ul>
      </div>

      <!-- 风险与规避 -->
      <div v-if="outcome.risks && outcome.risks.length > 0">
        <h4 class="font-medium text-gray-700 mb-1 flex items-center gap-1">
          <svg class="w-3.5 h-3.5 text-red-600" fill="currentColor" viewBox="0 0 20 20">
            <path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd" />
          </svg>
          风险与规避
        </h4>
        <ul class="space-y-1">
          <li v-for="(r, i) in outcome.risks" :key="i" class="text-gray-600 pl-5">
            <span class="text-gray-500 mr-1">{{ i + 1 }}.</span>
            <span class="text-red-700">{{ r.description }}</span>
            <span v-if="r.mitigation" class="text-green-700 ml-1">→ {{ r.mitigation }}</span>
          </li>
        </ul>
      </div>

      <!-- 遗留问题 -->
      <div v-if="outcome.open_issues && outcome.open_issues.length > 0">
        <h4 class="font-medium text-gray-700 mb-1 flex items-center gap-1">
          <svg class="w-3.5 h-3.5 text-yellow-600" fill="currentColor" viewBox="0 0 20 20">
            <path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clip-rule="evenodd" />
          </svg>
          遗留问题
        </h4>
        <ul class="space-y-1">
          <li v-for="(o, i) in outcome.open_issues" :key="i" class="text-gray-600 pl-5">
            <span class="text-gray-500 mr-1">{{ i + 1 }}.</span>
            {{ o.description }}
            <span v-if="o.next_step" class="text-purple-600 ml-1">→ 下一步: {{ o.next_step }}</span>
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { MeetingOutcomeData } from '@/types'

defineProps<{
  outcome: MeetingOutcomeData
}>()
</script>
