import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { Message, MeetingState, MeetingAgendaItem } from '@/types'

export const useChatStore = defineStore('chat', () => {
  // groupId -> messages
  const messagesMap = ref<Record<string, Message[]>>({})
  const streamingMessages = ref<Record<string, boolean>>({})
  const agentStatuses = ref<Record<string, Record<string, string>>>({}) // groupId -> {profileName: status}

  // 会议状态 groupId -> MeetingState
  const meetingStates = ref<Record<string, MeetingState>>({})

  function getMessages(groupId: string): Message[] {
    return messagesMap.value[groupId] || []
  }

  function addMessage(groupId: string, message: Message) {
    if (!messagesMap.value[groupId]) {
      messagesMap.value[groupId] = []
    }
    messagesMap.value[groupId].push(message)
  }

  function updateStreamingMessage(groupId: string, profileName: string, content: string, messageId?: string) {
    if (!messagesMap.value[groupId]) {
      messagesMap.value[groupId] = []
    }

    // 用messageId查找，或者用profileName + is_streaming查找
    let existingMsg: Message | undefined
    if (messageId) {
      existingMsg = messagesMap.value[groupId].find(m => m.id === messageId)
    }
    if (!existingMsg) {
      existingMsg = messagesMap.value[groupId].find(
        m => m.sender === profileName && m.is_streaming
      )
    }

    if (existingMsg) {
      existingMsg.content += content
    } else {
      // 创建新的流式消息
      const newMessage: Message = {
        id: messageId || `${Date.now()}-${profileName}`,
        group_id: groupId,
        sender: profileName,
        role: 'assistant',
        content,
        timestamp: new Date().toISOString(),
        is_streaming: true,
      }
      messagesMap.value[groupId].push(newMessage)
    }
  }

  function startStreamingMessage(groupId: string, profileName: string, messageId: string) {
    if (!messagesMap.value[groupId]) {
      messagesMap.value[groupId] = []
    }
    // 创建新的流式消息
    const newMessage: Message = {
      id: messageId,
      group_id: groupId,
      sender: profileName,
      role: 'assistant',
      content: '',
      timestamp: new Date().toISOString(),
      is_streaming: true,
    }
    messagesMap.value[groupId].push(newMessage)
  }

  function finalizeStreamingMessage(groupId: string, profileName: string, messageId?: string) {
    if (!messagesMap.value[groupId]) return

    let msg: Message | undefined
    if (messageId) {
      msg = messagesMap.value[groupId].find(m => m.id === messageId)
    }
    if (!msg) {
      msg = messagesMap.value[groupId].find(
        m => m.sender === profileName && m.is_streaming
      )
    }
    if (msg) {
      msg.is_streaming = false
    }
  }

  function setAgentStatus(groupId: string, profileName: string, status: string) {
    if (!agentStatuses.value[groupId]) {
      agentStatuses.value[groupId] = {}
    }
    agentStatuses.value[groupId][profileName] = status
  }

  function getAgentStatus(groupId: string, profileName: string): string {
    return agentStatuses.value[groupId]?.[profileName] || 'idle'
  }

  function clearMessages(groupId: string) {
    messagesMap.value[groupId] = []
  }

  // ====== 会议状态管理 ======

  function getMeetingState(groupId: string): MeetingState | null {
    return meetingStates.value[groupId] || null
  }

  function startMeeting(groupId: string, topic: string, hostAgent: string, participants: string[]) {
    meetingStates.value[groupId] = {
      isActive: true,
      topic,
      hostAgent,
      participants,
      agenda: [],
      currentPhase: 'agenda_planning',
      currentSpeaker: null,
      currentAgendaIndex: -1,
      minutes: '',
    }
  }

  function setMeetingAgenda(groupId: string, agenda: MeetingAgendaItem[]) {
    if (meetingStates.value[groupId]) {
      meetingStates.value[groupId].agenda = agenda
    }
  }

  function setMeetingPhase(groupId: string, phase: string) {
    if (meetingStates.value[groupId]) {
      meetingStates.value[groupId].currentPhase = phase
    }
  }

  function setMeetingCurrentSpeaker(groupId: string, speaker: string | null) {
    if (meetingStates.value[groupId]) {
      meetingStates.value[groupId].currentSpeaker = speaker
    }
  }

  function setMeetingAgendaIndex(groupId: string, index: number) {
    if (meetingStates.value[groupId]) {
      meetingStates.value[groupId].currentAgendaIndex = index
    }
  }

  function setMeetingMinutes(groupId: string, minutes: string) {
    if (meetingStates.value[groupId]) {
      meetingStates.value[groupId].minutes = minutes
    }
  }

  function endMeeting(groupId: string) {
    if (meetingStates.value[groupId]) {
      meetingStates.value[groupId].isActive = false
    }
  }

  function clearMeeting(groupId: string) {
    delete meetingStates.value[groupId]
  }

  async function fetchMessages(groupId: string) {
    try {
      const response = await fetch(`/api/groups/${groupId}/messages`)
      if (!response.ok) throw new Error('Failed to fetch messages')
      const data = await response.json()
      if (Array.isArray(data)) {
        messagesMap.value[groupId] = data
      }
    } catch (e) {
      console.error('Error fetching messages:', e)
    }
  }

  return {
    messagesMap,
    streamingMessages,
    agentStatuses,
    meetingStates,
    getMessages,
    addMessage,
    updateStreamingMessage,
    startStreamingMessage,
    finalizeStreamingMessage,
    setAgentStatus,
    getAgentStatus,
    clearMessages,
    // 会议相关
    getMeetingState,
    startMeeting,
    setMeetingAgenda,
    setMeetingPhase,
    setMeetingCurrentSpeaker,
    setMeetingAgendaIndex,
    setMeetingMinutes,
    endMeeting,
    clearMeeting,
    fetchMessages,
  }
})
