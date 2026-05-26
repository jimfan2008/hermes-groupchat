export interface ProfileInfo {
  name: string
  model_default?: string
  model_provider?: string
  gateway_port?: number
  personality?: string
  is_running: boolean
  config_path: string
}

export interface Message {
  id: string
  group_id: string
  sender: string
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp: string
  is_streaming?: boolean
  metadata?: Record<string, any>
}

export interface Group {
  id: string
  name: string
  description: string
  members: string[]
  host_agent?: string
  mode: 'discussion' | 'meeting'
  created_at: string
  messages: Message[]
}

export interface CreateGroupRequest {
  name: string
  description?: string
  members?: string[]
}

export interface UpdateGroupRequest {
  name?: string
  description?: string
  members?: string[]
  host_agent?: string
  mode?: 'discussion' | 'meeting'
}

export interface WebSocketMessage {
  type: string
  [key: string]: any
}

export interface MeetingAgendaItem {
  title: string
  description: string
  speakers: string[]
}

export interface MeetingState {
  isActive: boolean
  topic: string
  hostAgent: string
  participants: string[]
  agenda: MeetingAgendaItem[]
  currentPhase: string  // 'agenda_planning' | 'discussing' | 'summarizing' | 'completed'
  currentSpeaker: string | null
  currentAgendaIndex: number
  minutes: string
  outcomes?: MeetingOutcomeData
}

export interface MeetingOutcomeData {
  id: string
  meeting_topic: string
  decisions: { description: string; owner: string }[]
  todos: { description: string; assignee: string; deadline: string }[]
  risks: { description: string; mitigation: string }[]
  open_issues: { description: string; next_step: string }[]
}

export interface TaskItemData {
  id: string
  group_id: string
  meeting_id?: string
  assignee: string
  description: string
  deadline?: string
  status: string  // 'pending' | 'in_progress' | 'completed' | 'blocked'
  created_at: string
  completed_at?: string
  result?: string
}
