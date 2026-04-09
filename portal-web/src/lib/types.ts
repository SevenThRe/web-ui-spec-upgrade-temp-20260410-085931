export type PortalStepStatus =
  | 'done'
  | 'current'
  | 'ready'
  | 'pending'
  | 'error'
  | 'expired'

export type UiLanguage = 'zh' | 'en'

export interface PortalCapabilityArgument {
  name: string
  flags: string[]
  required: boolean
  positional: boolean
  help: string | null
  choices: string[] | null
  default: string | number | boolean | string[] | null
  nargs: string | null
  metavar: string | null
}

export interface PortalCapabilityCommand {
  name: string
  path: string[]
  command: string
  help: string | null
  description: string | null
  hidden: boolean
  arguments: PortalCapabilityArgument[]
  subcommands: PortalCapabilityCommand[]
  leaf: boolean
}

export interface PortalCapabilities {
  tool_name: string
  tool_version: string
  commands: PortalCapabilityCommand[]
  global_options: PortalCapabilityArgument[]
  ui_language: UiLanguage
  locale: string
}

export interface WorkspaceProfile {
  alias: string
  label: string
  back_root: string | null
  front_root: string | null
  front_repo: string | null
  back_repo: string | null
  portal_visible: boolean
  is_default: boolean
}

export interface ArtifactRecord {
  id: number
  task_id: number
  artifact_name: string
  file_name: string
  content_type: string
  size_bytes: number
  available: boolean
  retained: boolean
  expires_at: string | null
  created_at: string
  download_url: string
}

export interface PortalProgressStep {
  name: string
  status: PortalStepStatus
}

export interface PortalReviewFinding {
  source: string
  severity: string
  code: string
  message: string
  path?: string | null
  repairable: boolean
}

export interface PortalReviewReport {
  generated_at: string
  run_dir: string
  status: string
  summary: {
    errors: number
    warnings: number
    findings: number
  }
  findings: PortalReviewFinding[]
}

export interface PortalRepairReport {
  generated_at: string
  run_dir: string
  backup_config: string
  updated_config: string
  repaired_workbook: string
  applied_repairs: Array<Record<string, unknown>>
  skipped_findings: Array<Record<string, unknown>>
  export_meta: Record<string, unknown>
}

export interface PortalFeedbackItem {
  id: number
  task_id: number
  category: string
  severity: string
  summary: string
  detail: string | null
  created_at: string
}

export interface PortalTask {
  id: number
  uid: string
  task_kind: 'scan' | 'generate'
  status: string
  task_stage: string
  is_active: boolean
  workspace_alias: string
  workspace_label: string
  target_mode: string
  target_value: string
  engine: string
  quality_gate: string
  retain_artifacts: boolean
  parent_task_id: number | null
  parent_task_uid?: string | null
  selected_candidate_index: number | null
  selected_candidate: Record<string, unknown> | null
  scan_candidates: Array<Record<string, unknown>>
  candidate_count: number
  result: Record<string, unknown>
  warning_summary: string | null
  error_summary: string | null
  run_dir: string | null
  artifact_root: string | null
  created_at: string
  started_at: string | null
  completed_at: string | null
  expires_at: string | null
  updated_at: string
  progress_steps: PortalProgressStep[]
  artifacts?: ArtifactRecord[]
  artifact_count?: number
  child_tasks?: PortalTask[]
  review_report?: PortalReviewReport | null
  repair_report?: PortalRepairReport | null
  workbook_validation_report?: Record<string, unknown> | null
  feedback_items?: PortalFeedbackItem[]
}

export interface PortalSummary {
  access_urls: string[]
  workspaces: WorkspaceProfile[]
  recent_tasks: PortalTask[]
  status_counts: Record<string, number>
  queue_depth: number
  doctor_status: string
  time: string
  ui_language: UiLanguage
  locale: string
}

export interface PortalAdmin {
  doctor_report: Record<string, unknown>
  capabilities: Omit<PortalCapabilities, 'ui_language' | 'locale'>
  status_counts: Record<string, number>
  queue_depth: number
  worker_alive: boolean
  state_dir: string
  artifact_root: string
  artifact_ttl_seconds: number
  workspaces: WorkspaceProfile[]
  ui_language: UiLanguage
  locale: string
}

export interface PortalWorkspaceSetup {
  docapi_home: string
  alias_config_path: string
  default_alias: string | null
  suggested_back_root: string | null
  suggested_front_root: string | null
  visible_workspace_count: number
  hidden_workspace_count: number
  has_visible_workspaces: boolean
  detected_projects: PortalWorkspaceCandidate[]
}

export interface PortalWorkspaceCandidate {
  alias_name: string
  label: string
  project_root: string
  back_root: string
  front_root: string | null
  has_front_root: boolean
  source_base: string
  score: number
}

export interface PortalMutationResult {
  deleted_task_ids: number[]
  deleted_count: number
}

export interface CreateTaskRequest {
  workspace_alias: string
  target_mode?: string
  target_value: string
  quality_gate: string
  retain_artifacts: boolean
}

export interface GenerateTaskRequest {
  candidate_index: number
  retain_artifacts: boolean
}

export interface FeedbackCreateRequest {
  category: string
  severity: string
  summary: string
  detail?: string
}

export interface PurgeTasksRequest {
  statuses: string[]
}

export interface WorkspaceInitRequest {
  alias_name: string
  label?: string
  back_root: string
  front_root?: string
  front_repo?: string
  back_repo?: string
  portal_visible: boolean
  set_default: boolean
}

export interface WorkspaceUpdateRequest {
  label?: string
  back_root?: string
  front_root?: string
  front_repo?: string
  back_repo?: string
  portal_visible?: boolean
  set_default?: boolean
}

export interface WorkspaceInitResponse {
  workspace: WorkspaceProfile
  alias_config_path: string
  created: boolean
  default_alias: string | null
}
