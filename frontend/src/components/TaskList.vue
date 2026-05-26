<template>
  <div class="border rounded-lg bg-white shadow-sm overflow-hidden">
    <div class="bg-blue-50 px-4 py-2 flex items-center justify-between">
      <h3 class="text-sm font-semibold text-blue-800 flex items-center gap-2">
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
        </svg>
        待办任务
        <span v-if="pendingTasks.length > 0" class="bg-blue-200 text-blue-800 text-xs px-2 py-0.5 rounded-full">{{ pendingTasks.length }}</span>
      </h3>
      <button
        v-if="collapsible"
        @click="expanded = !expanded"
        class="text-xs text-blue-600 hover:text-blue-800"
      >
        {{ expanded ? '收起' : '展开' }}
      </button>
    </div>

    <div v-if="expanded" class="divide-y divide-gray-100">
      <div v-if="tasks.length === 0" class="p-4 text-center text-gray-400 text-sm">
        暂无待办任务
      </div>

      <div
        v-for="task in tasks"
        :key="task.id"
        class="px-4 py-2.5 hover:bg-gray-50 transition-colors"
      >
        <div class="flex items-start gap-2">
          <!-- 状态图标 -->
          <button
            @click="toggleTask(task)"
            class="mt-0.5 flex-shrink-0"
            :title="task.status === 'completed' ? '标记为未完成' : '标记为已完成'"
          >
            <svg
              v-if="task.status === 'completed'"
              class="w-4 h-4 text-green-600"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd" />
            </svg>
            <svg
              v-else-if="task.status === 'in_progress'"
              class="w-4 h-4 text-yellow-500"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.415-1.415L11 9.586V6z" clip-rule="evenodd" />
            </svg>
            <svg
              v-else
              class="w-4 h-4 text-gray-300 hover:text-gray-400"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <circle cx="12" cy="12" r="10" stroke-width="2" />
            </svg>
          </button>

          <!-- 任务内容 -->
          <div class="flex-1 min-w-0">
            <p :class="['text-sm', task.status === 'completed' ? 'text-gray-400 line-through' : 'text-gray-700']">
              {{ task.description }}
            </p>
            <div class="flex flex-wrap items-center gap-2 mt-1">
              <span class="text-xs bg-blue-100 text-blue-700 px-1.5 py-0.5 rounded">
                {{ task.assignee }}
              </span>
              <span v-if="task.deadline" class="text-xs text-orange-600">
                截止: {{ task.deadline }}
              </span>
              <span
                :class="[
                  'text-xs px-1.5 py-0.5 rounded',
                  task.status === 'pending' ? 'bg-gray-100 text-gray-600' :
                  task.status === 'in_progress' ? 'bg-yellow-100 text-yellow-700' :
                  task.status === 'completed' ? 'bg-green-100 text-green-700' :
                  'bg-red-100 text-red-700'
                ]"
              >
                {{ statusLabel(task.status) }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import type { TaskItemData } from '@/types'

const props = defineProps<{
  tasks: TaskItemData[]
  collapsible?: boolean
}>()

const emit = defineEmits<{
  (e: 'update-status', taskId: string, status: string): void
}>()

const expanded = ref(true)

const pendingTasks = computed(() => props.tasks.filter(t => t.status !== 'completed'))

function statusLabel(status: string): string {
  const labels: Record<string, string> = {
    'pending': '待处理',
    'in_progress': '进行中',
    'completed': '已完成',
    'blocked': '阻塞',
  }
  return labels[status] || status
}

function toggleTask(task: TaskItemData) {
  const newStatus = task.status === 'completed' ? 'pending' : 'completed'
  emit('update-status', task.id, newStatus)
}
</script>
