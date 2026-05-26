import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Group, CreateGroupRequest, UpdateGroupRequest } from '@/types'

export const useGroupsStore = defineStore('groups', () => {
  const groups = ref<Group[]>([])
  const currentGroupId = ref<string | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  const currentGroup = computed(() => {
    if (!currentGroupId.value) return null
    return groups.value.find(g => g.id === currentGroupId.value) || null
  })

  async function fetchGroups() {
    loading.value = true
    try {
      const response = await fetch('/api/groups/')
      if (!response.ok) throw new Error('Failed to fetch groups')
      const data = await response.json()
      console.log('Fetched groups:', data)
      groups.value = data
    } catch (e: any) {
      error.value = e.message
      console.error('Error fetching groups:', e)
    } finally {
      loading.value = false
    }
  }

  async function createGroup(request: CreateGroupRequest): Promise<Group | null> {
    try {
      const response = await fetch('/api/groups/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request),
      })
      if (!response.ok) throw new Error('Failed to create group')
      const group = await response.json()
      groups.value.push(group)
      return group
    } catch (e: any) {
      error.value = e.message
      return null
    }
  }

  async function deleteGroup(groupId: string) {
    try {
      const deletingCurrent = currentGroupId.value === groupId
      const response = await fetch(`/api/groups/${groupId}`, {
        method: 'DELETE',
      })
      if (!response.ok) throw new Error('Failed to delete group')
      groups.value = groups.value.filter(g => g.id !== groupId)
      if (deletingCurrent) {
        currentGroupId.value = groups.value.length > 0 ? groups.value[0].id : null
      }
    } catch (e: any) {
      error.value = e.message
    }
  }

  async function updateGroup(groupId: string, request: UpdateGroupRequest): Promise<Group | null> {
    try {
      const response = await fetch(`/api/groups/${groupId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request),
      })
      if (!response.ok) throw new Error('Failed to update group')
      const updatedGroup = await response.json()
      const index = groups.value.findIndex(g => g.id === groupId)
      if (index !== -1) {
        groups.value[index] = updatedGroup
      }
      return updatedGroup
    } catch (e: any) {
      error.value = e.message
      return null
    }
  }

  async function addMember(groupId: string, profileName: string) {
    try {
      const response = await fetch(`/api/groups/${groupId}/members`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ profile_name: profileName }),
      })
      if (!response.ok) throw new Error('Failed to add member')
      const updatedGroup = await response.json()
      const index = groups.value.findIndex(g => g.id === groupId)
      if (index !== -1) {
        groups.value[index] = updatedGroup
      }
    } catch (e: any) {
      error.value = e.message
    }
  }

  async function removeMember(groupId: string, profileName: string) {
    try {
      const response = await fetch(`/api/groups/${groupId}/members/${profileName}`, {
        method: 'DELETE',
      })
      if (!response.ok) throw new Error('Failed to remove member')
      const updatedGroup = await response.json()
      const index = groups.value.findIndex(g => g.id === groupId)
      if (index !== -1) {
        groups.value[index] = updatedGroup
      }
    } catch (e: any) {
      error.value = e.message
    }
  }

  function setCurrentGroup(groupId: string | null) {
    currentGroupId.value = groupId
  }

  return {
    groups,
    currentGroupId,
    currentGroup,
    loading,
    error,
    fetchGroups,
    createGroup,
    updateGroup,
    deleteGroup,
    addMember,
    removeMember,
    setCurrentGroup,
  }
})
