import { ref } from 'vue'
import type { WebSocketMessage } from '@/types'

// 单例WebSocket实例
let wsInstance: WebSocket | null = null
let connectedRef = ref(false)
let handlersRef = ref<Map<string, ((data: WebSocketMessage) => void)[]>>(new Map())
let reconnectAttempts = 0
const maxReconnectAttempts = 10
let reconnectTimer: number | null = null

function createWebSocket() {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const wsUrl = `${protocol}//${window.location.host}/ws`

  wsInstance = new WebSocket(wsUrl)

  wsInstance.onopen = () => {
    console.log('WebSocket connected')
    connectedRef.value = true
    reconnectAttempts = 0
    if (reconnectTimer) {
      clearTimeout(reconnectTimer)
      reconnectTimer = null
    }
  }

  wsInstance.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data) as WebSocketMessage
      handleMessage(data)
    } catch (e) {
      console.error('Failed to parse WebSocket message:', e)
    }
  }

  wsInstance.onclose = () => {
    console.log('WebSocket disconnected')
    connectedRef.value = false

    // 自动重连
    if (reconnectAttempts < maxReconnectAttempts) {
      reconnectAttempts++
      const delay = Math.min(1000 * Math.pow(2, reconnectAttempts), 30000)
      console.log(`Reconnecting in ${delay}ms...`)
      reconnectTimer = window.setTimeout(createWebSocket, delay)
    }
  }

  wsInstance.onerror = (error) => {
    console.error('WebSocket error:', error)
  }
}

function handleMessage(data: WebSocketMessage) {
  const eventHandlers = handlersRef.value.get(data.type)
  if (eventHandlers) {
    eventHandlers.forEach(handler => handler(data))
  }
}

// 初始化连接
createWebSocket()

export function useWebSocket() {
  function send(message: WebSocketMessage) {
    console.log('Sending WebSocket message:', message)
    if (wsInstance && wsInstance.readyState === WebSocket.OPEN) {
      wsInstance.send(JSON.stringify(message))
      console.log('Message sent successfully')
    } else {
      console.warn('WebSocket not connected, readyState:', wsInstance?.readyState)
    }
  }

  function subscribeToGroup(groupId: string) {
    send({ type: 'subscribe', group_id: groupId })
  }

  function unsubscribeFromGroup(groupId: string) {
    send({ type: 'unsubscribe', group_id: groupId })
  }

  function sendMessage(groupId: string, content: string) {
    send({ type: 'send_message', group_id: groupId, content })
  }

  function startMeeting(
    groupId: string,
    topic: string,
    hostAgent: string,
    options?: { meetingType?: string; durationMinutes?: number; preMaterials?: string; rules?: string[] }
  ) {
    send({
      type: 'start_meeting',
      group_id: groupId,
      topic,
      host_agent: hostAgent,
      meeting_type: options?.meetingType,
      duration_minutes: options?.durationMinutes,
      pre_materials: options?.preMaterials,
      rules: options?.rules,
    })
  }

  function stopMeeting(groupId: string) {
    send({ type: 'stop_meeting', group_id: groupId })
  }

  function sendIntervention(groupId: string, content: string) {
    send({ type: 'meeting_intervention', group_id: groupId, content })
  }

  function on(eventType: string, handler: (data: WebSocketMessage) => void) {
    if (!handlersRef.value.has(eventType)) {
      handlersRef.value.set(eventType, [])
    }
    handlersRef.value.get(eventType)!.push(handler)
  }

  function off(eventType: string, handler: (data: WebSocketMessage) => void) {
    const eventHandlers = handlersRef.value.get(eventType)
    if (eventHandlers) {
      const index = eventHandlers.indexOf(handler)
      if (index !== -1) {
        eventHandlers.splice(index, 1)
      }
    }
  }

  return {
    connected: connectedRef,
    send,
    subscribeToGroup,
    unsubscribeFromGroup,
    sendMessage,
    startMeeting,
    stopMeeting,
    sendIntervention,
    on,
    off,
  }
}
