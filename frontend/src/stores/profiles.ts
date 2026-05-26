import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { ProfileInfo } from '@/types'

export const useProfilesStore = defineStore('profiles', () => {
  const profiles = ref<ProfileInfo[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)

  const availableProfiles = computed(() => profiles.value)

  async function fetchProfiles() {
    loading.value = true
    error.value = null

    try {
      const response = await fetch('/api/profiles/')
      if (!response.ok) {
        throw new Error('Failed to fetch profiles')
      }
      profiles.value = await response.json()
    } catch (e: any) {
      error.value = e.message
      console.error('Error fetching profiles:', e)
    } finally {
      loading.value = false
    }
  }

  async function getProfile(name: string): Promise<ProfileInfo | null> {
    try {
      const response = await fetch(`/api/profiles/${name}`)
      if (!response.ok) {
        return null
      }
      return await response.json()
    } catch (e) {
      console.error('Error fetching profile:', e)
      return null
    }
  }

  return {
    profiles,
    loading,
    error,
    availableProfiles,
    fetchProfiles,
    getProfile,
  }
})
