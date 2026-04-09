import type {
  PortalCapabilities,
  CreateTaskRequest,
  FeedbackCreateRequest,
  GenerateTaskRequest,
  PortalAdmin,
  PortalFeedbackItem,
  PortalMutationResult,
  PortalSummary,
  PortalTask,
  PortalWorkspaceSetup,
  PurgeTasksRequest,
  WorkspaceInitRequest,
  WorkspaceInitResponse,
  WorkspaceUpdateRequest,
  WorkspaceProfile,
} from './types'

async function requestJson<T>(input: RequestInfo, init?: RequestInit): Promise<T> {
  const response = await fetch(input, {
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
    ...init,
  })

  if (!response.ok) {
    let detail = response.statusText
    try {
      const payload = await response.json()
      detail = String(payload.detail ?? payload.message ?? detail)
    } catch {
      detail = await response.text()
    }
    throw new Error(detail || `Request failed: ${response.status}`)
  }

  return response.json() as Promise<T>
}

export const portalApi = {
  getSummary() {
    return requestJson<PortalSummary>('/api/portal/summary')
  },

  getWorkspaces() {
    return requestJson<WorkspaceProfile[]>('/api/portal/workspaces')
  },

  getSetup() {
    return requestJson<PortalWorkspaceSetup>('/api/portal/setup')
  },

  getCapabilities() {
    return requestJson<PortalCapabilities>('/api/portal/capabilities')
  },

  initWorkspace(payload: WorkspaceInitRequest) {
    return requestJson<WorkspaceInitResponse>('/api/portal/workspaces/init', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  getWorkspace(alias: string) {
    return requestJson<WorkspaceProfile>(`/api/portal/workspaces/${alias}`)
  },

  updateWorkspace(alias: string, payload: WorkspaceUpdateRequest) {
    return requestJson<WorkspaceInitResponse>(`/api/portal/workspaces/${encodeURIComponent(alias)}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },

  getTasks(limit = 24, taskKind?: 'scan' | 'generate') {
    const params = new URLSearchParams({ limit: String(limit) })
    if (taskKind) {
      params.set('task_kind', taskKind)
    }
    return requestJson<PortalTask[]>(`/api/portal/tasks?${params.toString()}`)
  },

  getTask(taskRef: string) {
    return requestJson<PortalTask>(`/api/portal/tasks/${encodeURIComponent(taskRef)}`)
  },

  deleteTask(taskRef: string) {
    return requestJson<PortalMutationResult>(`/api/portal/tasks/${encodeURIComponent(taskRef)}`, {
      method: 'DELETE',
    })
  },

  purgeTasks(payload: PurgeTasksRequest) {
    return requestJson<PortalMutationResult>('/api/portal/tasks/purge', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  createTask(payload: CreateTaskRequest) {
    return requestJson<PortalTask>('/api/portal/tasks', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  generateTask(taskRef: string, payload: GenerateTaskRequest) {
    return requestJson<PortalTask>(`/api/portal/tasks/${encodeURIComponent(taskRef)}/generate`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  retryTask(taskRef: string) {
    return requestJson<PortalTask>(`/api/portal/tasks/${encodeURIComponent(taskRef)}/retry`, {
      method: 'POST',
    })
  },

  reviewTask(taskRef: string) {
    return requestJson<PortalTask>(`/api/portal/tasks/${encodeURIComponent(taskRef)}/review`, {
      method: 'POST',
    })
  },

  repairTask(taskRef: string) {
    return requestJson<PortalTask>(`/api/portal/tasks/${encodeURIComponent(taskRef)}/repair`, {
      method: 'POST',
    })
  },

  getTaskFeedback(taskRef: string) {
    return requestJson<PortalFeedbackItem[]>(`/api/portal/tasks/${encodeURIComponent(taskRef)}/feedback`)
  },

  createTaskFeedback(taskRef: string, payload: FeedbackCreateRequest) {
    return requestJson<PortalFeedbackItem>(`/api/portal/tasks/${encodeURIComponent(taskRef)}/feedback`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  getAdmin() {
    return requestJson<PortalAdmin>('/api/portal/admin')
  },
}
