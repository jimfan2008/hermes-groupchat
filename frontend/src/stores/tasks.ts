import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { MeetingOutcomeData, TaskItemData } from '@/types'

export const useTasksStore = defineStore('tasks', () => {
  // groupId -> MeetingOutcomeData[]
  const meetingOutcomes = ref<Record<string, MeetingOutcomeData[]>>({})
  // groupId -> TaskItemData[]
  const tasks = ref<Record<string, TaskItemData[]>>({})
  const loading = ref(false)

  function getMeetingOutcomes(groupId: string): MeetingOutcomeData[] {
    return meetingOutcomes.value[groupId] || []
  }

  function addMeetingOutcome(groupId: string, outcome: MeetingOutcomeData) {
    if (!meetingOutcomes.value[groupId]) {
      meetingOutcomes.value[groupId] = []
    }
    // 防止重复
    const exists = meetingOutcomes.value[groupId].find(o => o.id === outcome.id)
    if (!exists) {
      meetingOutcomes.value[groupId].push(outcome)
    }
  }

  function getTasks(groupId: string): TaskItemData[] {
    return tasks.value[groupId] || []
  }

  function getPendingTasks(assignee?: string): TaskItemData[] {
    const allTasks: TaskItemData[] = []
    for (const groupTasks of Object.values(tasks.value)) {
      for (const task of groupTasks) {
        if (task.status !== 'completed') {
          if (!assignee || task.assignee === assignee) {
            allTasks.push(task)
          }
        }
      }
    }
    return allTasks.sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
  }

  function addTask(groupId: string, task: TaskItemData) {
    if (!tasks.value[groupId]) {
      tasks.value[groupId] = []
    }
    const exists = tasks.value[groupId].find(t => t.id === task.id)
    if (!exists) {
      tasks.value[groupId].push(task)
    }
  }

  function updateTaskStatus(taskId: string, status: string) {
    for (const groupTasks of Object.values(tasks.value)) {
      const task = groupTasks.find(t => t.id === taskId)
      if (task) {
        task.status = status
        if (status === 'completed') {
          task.completed_at = new Date().toISOString()
        }
        break
      }
    }
  }

  async function fetchMeetingOutcomes(groupId: string) {
    try {
      const response = await fetch(`/api/groups/${groupId}/outcomes`)
      if (!response.ok) throw new Error('Failed to fetch meeting outcomes')
      const data = await response.json()
      if (Array.isArray(data)) {
        meetingOutcomes.value[groupId] = data
      }
    } catch (e) {
      console.error('Error fetching meeting outcomes:', e)
    }
  }

  async function fetchTasks(groupId: string) {
    try {
      const response = await fetch(`/api/groups/${groupId}/tasks`)
      if (!response.ok) throw new Error('Failed to fetch tasks')
      const data = await response.json()
      if (Array.isArray(data)) {
        tasks.value[groupId] = data
      }
    } catch (e) {
      console.error('Error fetching tasks:', e)
    }
  }

  return {
    meetingOutcomes,
    tasks,
    loading,
    getMeetingOutcomes,
    addMeetingOutcome,
    getTasks,
    getPendingTasks,
    addTask,
    updateTaskStatus,
    fetchMeetingOutcomes,
    fetchTasks,
  }
})
