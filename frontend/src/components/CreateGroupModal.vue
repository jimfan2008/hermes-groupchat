<template>
  <div class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
    <div class="bg-gray-800 rounded-lg shadow-xl w-full max-w-md p-6">
      <div class="flex items-center justify-between mb-4">
        <h2 class="text-xl font-semibold text-white">创建新群组</h2>
        <button @click="$emit('close')" class="text-gray-400 hover:text-white">
          <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      <form @submit.prevent="handleSubmit">
        <!-- Name -->
        <div class="mb-4">
          <label class="block text-sm font-medium text-gray-300 mb-2">群组名称</label>
          <input
            v-model="form.name"
            type="text"
            required
            class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white focus:outline-none focus:border-blue-500"
            placeholder="输入群组名称"
          />
        </div>

        <!-- Description -->
        <div class="mb-4">
          <label class="block text-sm font-medium text-gray-300 mb-2">描述（可选）</label>
          <textarea
            v-model="form.description"
            rows="2"
            class="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-white focus:outline-none focus:border-blue-500"
            placeholder="输入群组描述"
          ></textarea>
        </div>

        <!-- Members Selection -->
        <div class="mb-6">
          <label class="block text-sm font-medium text-gray-300 mb-2">选择成员</label>
          <div v-if="profilesStore.loading" class="text-gray-400 text-sm">加载中...</div>
          <div v-else class="max-h-48 overflow-y-auto border border-gray-600 rounded p-2">
            <div
              v-for="profile in profilesStore.profiles"
              :key="profile.name"
              @click="toggleMember(profile.name)"
              :class="[
                'px-3 py-2 rounded cursor-pointer flex items-center gap-2',
                form.members.includes(profile.name)
                  ? 'bg-blue-600'
                  : 'hover:bg-gray-700'
              ]"
            >
              <div
                :class="[
                  'w-4 h-4 border rounded',
                  form.members.includes(profile.name)
                    ? 'bg-white border-white'
                    : 'border-gray-400'
                ]"
              >
                <svg v-if="form.members.includes(profile.name)" class="w-4 h-4 text-blue-600" fill="currentColor" viewBox="0 0 20 20">
                  <path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd" />
                </svg>
              </div>
              <span class="text-white">{{ profile.name }}</span>
            </div>
          </div>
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
            :disabled="!form.name || creating"
            class="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {{ creating ? '创建中...' : '创建' }}
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useProfilesStore } from '@/stores/profiles'

const emit = defineEmits<{
  close: []
  create: [data: { name: string; description: string; members: string[] }]
}>()

const profilesStore = useProfilesStore()

const form = ref({
  name: '',
  description: '',
  members: [] as string[],
})

const creating = ref(false)

function toggleMember(name: string) {
  const index = form.value.members.indexOf(name)
  if (index === -1) {
    form.value.members.push(name)
  } else {
    form.value.members.splice(index, 1)
  }
}

async function handleSubmit() {
  if (!form.value.name || creating.value) return

  creating.value = true
  try {
    emit('create', {
      name: form.value.name,
      description: form.value.description,
      members: [...form.value.members],
    })
  } finally {
    creating.value = false
  }
}

onMounted(() => {
  profilesStore.fetchProfiles()
})
</script>
