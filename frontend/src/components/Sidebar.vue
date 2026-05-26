<template>
  <div class="w-64 bg-gray-900 text-white flex flex-col h-full">
    <!-- Header -->
    <div class="p-4 border-b border-gray-700">
      <h1 class="text-xl font-bold">Hermes Chat</h1>
    </div>

    <!-- Groups List -->
    <div class="flex-1 overflow-y-auto p-2">
      <div class="mb-4">
        <div class="flex items-center justify-between px-2 py-2">
          <span class="text-xs font-semibold text-gray-400 uppercase">群聊</span>
          <button
            @click="showCreateModal = true"
            class="p-1 hover:bg-gray-700 rounded"
            title="新建群组"
          >
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
            </svg>
          </button>
        </div>

        <div v-if="groupsStore.loading" class="px-2 py-4 text-center text-gray-400 text-sm">
          加载中...
        </div>

        <div
          v-for="group in groupsStore.groups"
          :key="group.id"
          @click="selectGroup(group.id)"
          :class="[
            'px-3 py-2 rounded cursor-pointer mb-1 transition-colors',
            groupsStore.currentGroupId === group.id
              ? 'bg-gray-700'
              : 'hover:bg-gray-800'
          ]"
        >
          <div class="flex items-start justify-between gap-2">
            <div class="min-w-0">
              <div class="font-medium truncate">{{ group.name }}</div>
              <div class="text-xs text-gray-400 truncate">
                {{ group.members.length }} 成员
              </div>
            </div>

            <div class="flex items-center gap-1">
              <button
                @click.stop="openManageModal(group.id)"
                :disabled="group.mode === 'meeting'"
                :class="[
                  'p-1 rounded text-gray-300',
                  group.mode === 'meeting'
                    ? 'opacity-40 cursor-not-allowed'
                    : 'hover:bg-gray-600 hover:text-white'
                ]"
                :title="group.mode === 'meeting' ? '会议进行中，暂不可管理群' : '管理群'"
              >
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 4h2m-1 0v16m8-8H4" />
                </svg>
              </button>
              <button
                @click.stop="handleDeleteGroup(group.id, group.name)"
                :disabled="group.mode === 'meeting'"
                :class="[
                  'p-1 rounded text-gray-300',
                  group.mode === 'meeting'
                    ? 'opacity-40 cursor-not-allowed'
                    : 'hover:bg-red-700 hover:text-white'
                ]"
                :title="group.mode === 'meeting' ? '会议进行中，暂不可删除群' : '删除群'"
              >
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-1 12a2 2 0 01-2 2H8a2 2 0 01-2-2L5 7m5-3h4m-7 3h10" />
                </svg>
              </button>
            </div>
          </div>
        </div>

        <div v-if="!groupsStore.loading && groupsStore.groups.length === 0" class="px-2 py-4 text-center text-gray-500 text-sm">
          暂无群聊
        </div>
      </div>
    </div>

    <!-- Connection Status -->
    <div class="p-3 border-t border-gray-700">
      <div class="flex items-center gap-2 text-sm">
        <div
          :class="[
            'w-2 h-2 rounded-full',
            wsConnected ? 'bg-green-500' : 'bg-red-500'
          ]"
        ></div>
        <span class="text-gray-400">
          {{ wsConnected ? '已连接' : '未连接' }}
        </span>
      </div>
    </div>
  </div>

  <!-- Create Group Modal -->
  <CreateGroupModal
    v-if="showCreateModal"
    @close="showCreateModal = false"
    @create="handleCreateGroup"
  />

  <ManageGroupModal
    v-if="showManageModal && managingGroup"
    :group="managingGroup"
    @close="closeManageModal"
  />
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useGroupsStore } from '@/stores/groups'
import { useWebSocket } from '@/composables/useWebSocket'
import CreateGroupModal from './CreateGroupModal.vue'
import ManageGroupModal from './ManageGroupModal.vue'

const groupsStore = useGroupsStore()
const { connected: wsConnected, subscribeToGroup } = useWebSocket()

const showCreateModal = ref(false)
const showManageModal = ref(false)
const managingGroupId = ref<string | null>(null)
const managingGroup = computed(() => {
  if (!managingGroupId.value) return null
  return groupsStore.groups.find(group => group.id === managingGroupId.value) || null
})

async function selectGroup(groupId: string) {
  groupsStore.setCurrentGroup(groupId)
  subscribeToGroup(groupId)
}

async function handleCreateGroup(data: { name: string; description: string; members: string[] }) {
  const group = await groupsStore.createGroup({
    name: data.name,
    description: data.description,
    members: data.members,
  })

  if (group) {
    showCreateModal.value = false
    selectGroup(group.id)
  }
}

function openManageModal(groupId: string) {
  managingGroupId.value = groupId
  showManageModal.value = true
}

function closeManageModal() {
  showManageModal.value = false
  managingGroupId.value = null
}

async function handleDeleteGroup(groupId: string, groupName: string) {
  const target = groupsStore.groups.find(group => group.id === groupId)
  if (!target || target.mode === 'meeting') return

  const confirmed = window.confirm(`确认删除群组「${groupName}」吗？该操作不可恢复。`)
  if (!confirmed) return
  await groupsStore.deleteGroup(groupId)

  if (groupsStore.currentGroupId) {
    subscribeToGroup(groupsStore.currentGroupId)
  }
}

onMounted(() => {
  groupsStore.fetchGroups()
})
</script>
