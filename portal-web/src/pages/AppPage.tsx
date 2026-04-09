import { AlertCircle, ArrowRight, FileDown, RefreshCcw, Trash2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { LanguageToggle } from '../components/LanguageToggle'
import { portalApi } from '../lib/api'
import { detectBrowserLanguage, formatPortalTime, portalCopy } from '../lib/i18n'
import type {
  PortalCapabilities,
  PortalCapabilityCommand,
  PortalProgressStep,
  PortalTask,
  PortalWorkspaceCandidate,
  PortalWorkspaceSetup,
  UiLanguage,
  WorkspaceProfile,
} from '../lib/types'

type AppCopyLabels = {
  kindScan: string
  kindGenerate: string
  statusQueued: string
  statusRunning: string
  statusCompleted: string
  statusFailed: string
  statusExpired: string
  statusCancelled: string
  pending: string
  deleteTask: string
}

type AppInputLabels = {
  inputModeApi: string
  inputModePackage: string
  inputModePath: string
}

function formatSize(size: number) {
  if (!Number.isFinite(size) || size <= 0) {
    return '0 B'
  }

  const units = ['B', 'KB', 'MB', 'GB']
  let current = size
  let unitIndex = 0
  while (current >= 1024 && unitIndex < units.length - 1) {
    current /= 1024
    unitIndex += 1
  }
  return `${current.toFixed(current >= 10 || unitIndex === 0 ? 0 : 1)} ${units[unitIndex]}`
}

function readCandidateValue(candidate: Record<string, unknown>, key: string) {
  const value = candidate[key]
  return typeof value === 'string' || typeof value === 'number' ? String(value) : ''
}

function inferInputMode(rawValue: string): 'api' | 'package' | 'path' | 'empty' {
  const value = rawValue.trim()
  if (!value) {
    return 'empty'
  }
  const lower = value.toLowerCase()
  if (lower.startsWith('/api/') || lower.startsWith('api/')) {
    return 'api'
  }
  if (
    /^[a-z]:[\\/]/i.test(value) ||
    value.startsWith('./') ||
    value.startsWith('../') ||
    value.includes('/') ||
    value.includes('\\') ||
    value.endsWith('.java')
  ) {
    return 'path'
  }
  return 'package'
}

function inputModeLabel(mode: 'api' | 'package' | 'path', copy: AppInputLabels) {
  switch (mode) {
    case 'api':
      return copy.inputModeApi
    case 'package':
      return copy.inputModePackage
    case 'path':
      return copy.inputModePath
  }
}

function inputModeNextStep(
  mode: 'api' | 'package' | 'path',
  copy: AppInputLabels & {
    inputNextApi: string
    inputNextPackage: string
    inputNextPath: string
  },
) {
  switch (mode) {
    case 'api':
      return copy.inputNextApi
    case 'package':
      return copy.inputNextPackage
    case 'path':
      return copy.inputNextPath
  }
}

function taskInputSummary(task: PortalTask, copy: AppInputLabels) {
  const inferredMode = inferInputMode(task.target_value)
  const mode =
    task.target_mode === 'api' || task.target_mode === 'package' || task.target_mode === 'path'
      ? task.target_mode
      : inferredMode === 'empty'
        ? 'package'
        : inferredMode
  return `${inputModeLabel(mode, copy)} · ${task.target_value}`
}

function taskKindLabel(kind: PortalTask['task_kind'], copy: AppCopyLabels) {
  return kind === 'scan' ? copy.kindScan : copy.kindGenerate
}

function taskStatusLabel(status: string, copy: AppCopyLabels) {
  switch (status) {
    case 'queued':
      return copy.statusQueued
    case 'running':
      return copy.statusRunning
    case 'completed':
      return copy.statusCompleted
    case 'failed':
      return copy.statusFailed
    case 'expired':
      return copy.statusExpired
    case 'cancelled':
      return copy.statusCancelled
    default:
      return status
  }
}

function statusClasses(status: string) {
  switch (status) {
    case 'completed':
      return 'border-[#0f766e]/16 bg-[#f3fbf7] text-[#0f766e]'
    case 'queued':
    case 'running':
      return 'border-[#3556f5]/16 bg-[#f3f6ff] text-[#3556f5]'
    case 'failed':
      return 'border-[#dc2626]/14 bg-[#fff5f5] text-[#991b1b]'
    case 'expired':
      return 'border-[#c2410c]/14 bg-[#fff8f1] text-[#9a3412]'
    default:
      return 'border-[#0f172a]/8 bg-white text-[#475569]'
  }
}

function stepClasses(status: PortalProgressStep['status']) {
  switch (status) {
    case 'done':
      return 'border-[#0f766e]/18 bg-[#ecfdf5] text-[#0f766e]'
    case 'current':
    case 'ready':
      return 'border-[#3556f5]/18 bg-[#eef2ff] text-[#3556f5]'
    case 'error':
      return 'border-[#dc2626]/16 bg-[#fef2f2] text-[#991b1b]'
    case 'expired':
      return 'border-[#c2410c]/16 bg-[#fff7ed] text-[#9a3412]'
    default:
      return 'border-[#0f172a]/8 bg-[#fbf8f2] text-[#475569]'
  }
}

function RuntimeFact({
  label,
  value,
  mono,
}: {
  label: string
  value: string
  mono?: boolean
}) {
  return (
    <div className="rounded-lg border border-[#e7e1d8] bg-white px-3 py-3">
      <p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-[#94a3b8]">{label}</p>
      <p className={`mt-2 text-sm text-[#0f172a] ${mono ? 'break-all font-mono text-[12px]' : 'font-medium'}`}>
        {value}
      </p>
    </div>
  )
}

function TaskRailCard({
  task,
  isSelected,
  language,
  copy,
  inputCopy,
  onDelete,
  deleting,
}: {
  task: PortalTask
  isSelected: boolean
  language: UiLanguage
  copy: AppCopyLabels
  inputCopy: AppInputLabels
  onDelete: (taskUid: string) => void
  deleting: boolean
}) {
  return (
    <article
      className={`block rounded-lg border px-3 py-3 transition-colors ${
        isSelected ? 'border-[#3556f5]/28 bg-[#f7f9ff]' : 'border-[#e7e1d8] bg-white hover:border-[#d8d0c3]'
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <Link to={`/app/tasks/${task.uid}`} className="min-w-0 flex-1">
          <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#64748b]">
            {taskKindLabel(task.task_kind, copy)} · {task.uid}
          </p>
          <h3 className="mt-1.5 truncate text-[15px] font-semibold text-[#0f172a]">
            {task.workspace_label}
          </h3>
        </Link>
        <div className="flex items-start gap-2">
          <span className={`rounded-md border px-2 py-1 text-[10px] font-semibold uppercase tracking-[0.12em] ${statusClasses(task.status)}`}>
            {taskStatusLabel(task.status, copy)}
          </span>
          <button
            type="button"
            onClick={() => onDelete(task.uid)}
            disabled={deleting || task.is_active}
            aria-label={`${copy.deleteTask} ${task.uid}`}
            className="inline-flex h-8 w-8 items-center justify-center rounded-md border border-[#e7e1d8] bg-white text-[#64748b] transition-colors hover:border-[#d8d0c3] hover:text-[#0f172a] disabled:cursor-not-allowed disabled:opacity-45"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        </div>
      </div>
      <Link to={`/app/tasks/${task.uid}`} className="mt-2 block">
        <p className="line-clamp-2 text-sm text-[#475569]">
          {taskInputSummary(task, inputCopy)}
        </p>
        <div className="mt-3 flex flex-wrap gap-2 text-[11px] text-[#64748b]">
          <span>{task.task_stage}</span>
          <span>·</span>
          <span>{formatPortalTime(language, task.updated_at, copy.pending)}</span>
        </div>
      </Link>
    </article>
  )
}

function progressSummary(steps: PortalProgressStep[]) {
  const highlighted =
    steps.find((step) => step.status === 'current') ??
    steps.find((step) => step.status === 'error') ??
    steps.find((step) => step.status === 'ready')

  if (highlighted) {
    return `${highlighted.name} · ${highlighted.status}`
  }

  if (steps.length === 0) {
    return ''
  }

  const lastDone = [...steps].reverse().find((step) => step.status === 'done')
  return lastDone ? `${lastDone.name} · done` : `${steps.length} steps`
}

function applyWorkspaceCandidate(
  candidate: PortalWorkspaceCandidate,
  setters: {
    setInitAliasName: (value: string) => void
    setInitLabel: (value: string) => void
    setInitBackRoot: (value: string) => void
    setInitFrontRoot: (value: string) => void
  },
) {
  setters.setInitAliasName(candidate.alias_name)
  setters.setInitLabel(candidate.label)
  setters.setInitBackRoot(candidate.back_root)
  setters.setInitFrontRoot(candidate.front_root ?? '')
}

function findCapabilityCommand(
  commands: PortalCapabilityCommand[],
  commandPath: readonly string[],
): PortalCapabilityCommand | null {
  const [head, ...tail] = commandPath
  const command = commands.find((item) => item.name === head) ?? null
  if (!command) {
    return null
  }
  if (tail.length === 0) {
    return command
  }
  return findCapabilityCommand(command.subcommands, tail)
}

function readCapabilityChoices(
  capabilities: PortalCapabilities | null,
  commandPath: readonly string[],
  argumentName: string,
): string[] {
  if (!capabilities) {
    return []
  }
  const command = findCapabilityCommand(capabilities.commands, commandPath)
  const argument = command?.arguments.find((item) => item.name === argumentName)
  return argument?.choices ?? []
}

function qualityGateLabel(
  gate: string,
  copy: {
    qualityReport: string
    qualityStrict: string
    qualityOff?: string
  },
) {
  switch (gate) {
    case 'report':
      return copy.qualityReport
    case 'strict':
      return copy.qualityStrict
    case 'off':
      return copy.qualityOff ?? 'Off'
    default:
      return gate
  }
}

function presentTaskError(
  error: string | null | undefined,
  language: UiLanguage,
) {
  if (!error) {
    return null
  }

  if (error.includes('generic fallback は廃止しました。明示 profile 未対応の API です:')) {
    const route = error.split(':').slice(1).join(':').trim()
    return language === 'zh'
      ? `当前版本还未支持这条接口的规格生成：${route || '该接口'}`
      : `This API route is not supported by the current spec profile yet: ${route || 'this route'}`
  }

  if (error.includes('gaibuDataTorikomi') && error.includes('generic fallback')) {
    return language === 'zh'
      ? '当前版本不允许使用通用兜底规则生成这类接口，请先补齐明确的规格模板。'
      : 'Generic fallback is disabled for this route family. Add an explicit spec profile first.'
  }

  return error
}

export function AppPage() {
  const navigate = useNavigate()
  const { taskUid } = useParams()
  const [language, setLanguage] = useState<UiLanguage>(detectBrowserLanguage())
  const [manualLanguage, setManualLanguage] = useState<UiLanguage | null>(null)
  const [workspaces, setWorkspaces] = useState<WorkspaceProfile[]>([])
  const [setupInfo, setSetupInfo] = useState<PortalWorkspaceSetup | null>(null)
  const [capabilities, setCapabilities] = useState<PortalCapabilities | null>(null)
  const [tasks, setTasks] = useState<PortalTask[]>([])
  const [selectedTask, setSelectedTask] = useState<PortalTask | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [actionSuccess, setActionSuccess] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [workspaceAlias, setWorkspaceAlias] = useState('')
  const [targetValue, setTargetValue] = useState('/api/aplAprList/show')
  const [qualityGate, setQualityGate] = useState('report')
  const [retainArtifacts, setRetainArtifacts] = useState(false)
  const [initAliasName, setInitAliasName] = useState('')
  const [initLabel, setInitLabel] = useState('')
  const [initBackRoot, setInitBackRoot] = useState('')
  const [initFrontRoot, setInitFrontRoot] = useState('')
  const [initPortalVisible, setInitPortalVisible] = useState(true)
  const [initSetDefault, setInitSetDefault] = useState(true)
  const [feedbackCategory, setFeedbackCategory] = useState('quality')
  const [feedbackSeverity, setFeedbackSeverity] = useState('medium')
  const [feedbackSummary, setFeedbackSummary] = useState('')
  const [feedbackDetail, setFeedbackDetail] = useState('')

  const copy = portalCopy[language]
  const hasWorkspaces = workspaces.length > 0
  const activeTaskUid = taskUid ?? selectedTask?.uid ?? null
  const detectedInputMode = inferInputMode(targetValue)
  const hasFinishedTasks = tasks.some((task) => ['completed', 'failed', 'expired', 'cancelled'].includes(task.status))
  const qualityGateChoices = readCapabilityChoices(capabilities, ['scan'], 'quality_gate')
  const qualityGateOptions = qualityGateChoices.length > 0 ? qualityGateChoices : ['report', 'strict']

  useEffect(() => {
    document.documentElement.lang = language === 'zh' ? 'zh-CN' : 'en'
  }, [language])

  async function refreshDashboard(selectedUid?: string | null) {
    const [summaryPayload, workspacePayload, taskPayload, setupPayload, capabilitiesPayload] = await Promise.all([
      portalApi.getSummary(),
      portalApi.getWorkspaces(),
      portalApi.getTasks(24, 'generate'),
      portalApi.getSetup(),
      portalApi.getCapabilities(),
    ])

    if (!manualLanguage) {
      setLanguage(summaryPayload.ui_language)
    }
    setWorkspaces(workspacePayload)
    setSetupInfo(setupPayload)
    setCapabilities(capabilitiesPayload)
    setTasks(taskPayload)

    const detailUid = selectedUid ?? taskUid ?? selectedTask?.uid ?? null
    if (detailUid) {
      const detailPayload = await portalApi.getTask(detailUid)
      setSelectedTask(detailPayload)
    } else {
      setSelectedTask(null)
    }
  }

  useEffect(() => {
    let cancelled = false

    const load = async () => {
      try {
        if (!cancelled) {
          setLoading(true)
        }
        await refreshDashboard()
        if (!cancelled) {
          setError(null)
        }
      } catch (cause) {
        if (!cancelled) {
          setError(cause instanceof Error ? cause.message : copy.app.loadFailed)
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    void load()

    return () => {
      cancelled = true
    }
  }, [manualLanguage, taskUid, copy.app.loadFailed])

  useEffect(() => {
    if (qualityGateOptions.includes(qualityGate)) {
      return
    }
    setQualityGate(qualityGateOptions[0] ?? 'report')
  }, [qualityGate, qualityGateOptions])

  useEffect(() => {
    if (!selectedTask?.is_active) {
      return
    }

    let cancelled = false

    const refreshActiveTask = async () => {
      try {
        const [taskPayload, taskList] = await Promise.all([
          portalApi.getTask(selectedTask.uid),
          portalApi.getTasks(24, 'generate'),
        ])
        if (cancelled) {
          return
        }
        setSelectedTask(taskPayload)
        setTasks(taskList)
      } catch (cause) {
        if (!cancelled) {
          setError(cause instanceof Error ? cause.message : copy.app.refreshFailed)
        }
      }
    }

    const timer = window.setInterval(() => {
      void refreshActiveTask()
    }, 5000)

    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [selectedTask?.uid, selectedTask?.is_active, copy.app.refreshFailed])

  useEffect(() => {
    if (workspaceAlias || workspaces.length === 0) {
      return
    }
    const nextAlias = workspaces.find((item) => item.is_default)?.alias ?? workspaces[0].alias
    setWorkspaceAlias(nextAlias)
  }, [workspaceAlias, workspaces])

  useEffect(() => {
    if (!setupInfo || hasWorkspaces) {
      return
    }
    const firstCandidate = setupInfo.detected_projects[0]
    if (firstCandidate) {
      if (!initAliasName.trim()) {
        setInitAliasName(firstCandidate.alias_name)
      }
      if (!initLabel.trim()) {
        setInitLabel(firstCandidate.label)
      }
      if (!initBackRoot.trim()) {
        setInitBackRoot(firstCandidate.back_root)
      }
      if (!initFrontRoot.trim() && firstCandidate.front_root) {
        setInitFrontRoot(firstCandidate.front_root)
      }
      return
    }
    if (!initAliasName.trim()) {
      setInitAliasName(setupInfo.default_alias ?? 'main')
    }
    if (!initLabel.trim()) {
      setInitLabel(language === 'zh' ? '主工作区' : 'Main Workspace')
    }
    if (!initBackRoot.trim() && setupInfo.suggested_back_root) {
      setInitBackRoot(setupInfo.suggested_back_root)
    }
    if (!initFrontRoot.trim() && setupInfo.suggested_front_root) {
      setInitFrontRoot(setupInfo.suggested_front_root)
    }
  }, [hasWorkspaces, initAliasName, initBackRoot, initFrontRoot, initLabel, language, setupInfo])

  async function handleCreateTask(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitting(true)
    setActionError(null)
    setActionSuccess(null)

    try {
      const task = await portalApi.createTask({
        workspace_alias: workspaceAlias,
        target_mode: 'auto',
        target_value: targetValue.trim(),
        quality_gate: qualityGate,
        retain_artifacts: retainArtifacts,
      })
      setSelectedTask(task)
      await refreshDashboard(task.uid)
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : copy.app.createFailed)
    } finally {
      setSubmitting(false)
    }
  }

  async function handleGenerate(candidateIndex: number) {
    if (!selectedTask) {
      return
    }

    setSubmitting(true)
    setActionError(null)
    setActionSuccess(null)
    try {
      const task = await portalApi.generateTask(selectedTask.uid, {
        candidate_index: candidateIndex,
        retain_artifacts: retainArtifacts,
      })
      setSelectedTask(task)
      await refreshDashboard(task.uid)
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : copy.app.generateFailed)
    } finally {
      setSubmitting(false)
    }
  }

  async function handleRetry() {
    if (!selectedTask) {
      return
    }

    setSubmitting(true)
    setActionError(null)
    setActionSuccess(null)
    try {
      const task = await portalApi.retryTask(selectedTask.uid)
      setSelectedTask(task)
      await refreshDashboard(task.uid)
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : copy.app.retryFailed)
    } finally {
      setSubmitting(false)
    }
  }

  async function handleReview() {
    if (!selectedTask) {
      return
    }

    setSubmitting(true)
    setActionError(null)
    setActionSuccess(null)
    try {
      const task = await portalApi.reviewTask(selectedTask.uid)
      setSelectedTask(task)
      await refreshDashboard(task.uid)
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : copy.app.reviewFailed)
    } finally {
      setSubmitting(false)
    }
  }

  async function handleRepair() {
    if (!selectedTask) {
      return
    }

    setSubmitting(true)
    setActionError(null)
    setActionSuccess(null)
    try {
      const task = await portalApi.repairTask(selectedTask.uid)
      setSelectedTask(task)
      await refreshDashboard(task.uid)
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : copy.app.repairFailed)
    } finally {
      setSubmitting(false)
    }
  }

  async function handleSubmitFeedback(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!selectedTask || !feedbackSummary.trim()) {
      return
    }

    setSubmitting(true)
    setActionError(null)
    setActionSuccess(null)
    try {
      await portalApi.createTaskFeedback(selectedTask.uid, {
        category: feedbackCategory,
        severity: feedbackSeverity,
        summary: feedbackSummary.trim(),
        detail: feedbackDetail.trim(),
      })
      setFeedbackSummary('')
      setFeedbackDetail('')
      await refreshDashboard(selectedTask.uid)
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : copy.app.feedbackFailed)
    } finally {
      setSubmitting(false)
    }
  }

  async function handleInitWorkspace(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitting(true)
    setActionError(null)
    setActionSuccess(null)

    try {
      const result = await portalApi.initWorkspace({
        alias_name: initAliasName.trim(),
        label: initLabel.trim(),
        back_root: initBackRoot.trim(),
        front_root: initFrontRoot.trim(),
        portal_visible: initPortalVisible,
        set_default: initSetDefault,
      })
      setWorkspaceAlias(result.workspace.alias)
      await refreshDashboard()
      setActionSuccess(result.created ? copy.app.workspaceInitSuccessCreated : copy.app.workspaceInitSuccessUpdated)
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : copy.app.createFailed)
    } finally {
      setSubmitting(false)
    }
  }

  async function handleDeleteTask(taskUid: string) {
    setSubmitting(true)
    setActionError(null)
    setActionSuccess(null)

    try {
      await portalApi.deleteTask(taskUid)
      const nextTaskUid = activeTaskUid === taskUid ? null : activeTaskUid
      await refreshDashboard(nextTaskUid)
      if (nextTaskUid) {
        navigate(`/app/tasks/${nextTaskUid}`)
      } else {
        navigate('/app')
      }
      setActionSuccess(copy.app.deleteTaskDone)
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : copy.app.deleteFailed)
    } finally {
      setSubmitting(false)
    }
  }

  async function handlePurgeFinished() {
    setSubmitting(true)
    setActionError(null)
    setActionSuccess(null)

    try {
      const result = await portalApi.purgeTasks({ statuses: ['completed', 'failed', 'expired', 'cancelled'] })
      await refreshDashboard()
      navigate('/app')
      if (result.deleted_count > 0) {
        setActionSuccess(copy.app.clearFinishedDone)
      }
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : copy.app.deleteFailed)
    } finally {
      setSubmitting(false)
    }
  }

  const reviewReport = selectedTask?.review_report ?? null
  const feedbackItems = selectedTask?.feedback_items ?? []
  const hasRepairableFindings = Boolean(reviewReport?.findings.some((item) => item.repairable))
  const workbookArtifacts = (selectedTask?.artifacts ?? []).filter((artifact) =>
    artifact.file_name.toLowerCase().endsWith('.xlsx'),
  )
  const technicalArtifacts = (selectedTask?.artifacts ?? []).filter(
    (artifact) => !artifact.file_name.toLowerCase().endsWith('.xlsx'),
  )
  const selectedCandidate = selectedTask?.selected_candidate ?? null
  const progressText = selectedTask ? progressSummary(selectedTask.progress_steps) : ''
  const reviewSummaryText = reviewReport
    ? `${reviewReport.summary.findings} ${copy.app.reviewFindings}`
    : copy.app.reviewNotRun
  const feedbackSummaryText =
    feedbackItems.length > 0
      ? `${feedbackItems.length} ${copy.app.feedbackEntries}`
      : copy.app.feedbackEmpty
  const visibleTaskError = presentTaskError(selectedTask?.error_summary, language)

  return (
    <div className="min-h-screen bg-[#f7f5f1] text-[#0f172a]">

      <a
        href="#app-main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-5 focus:top-4 focus:z-50 focus:rounded-full focus:bg-[#0f172a] focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-white"
      >
        {copy.common.skipToMain}
      </a>

      <header className="mx-auto flex w-full max-w-[1500px] flex-col gap-4 border-b border-[#e7e1d8] px-5 py-4 sm:px-8 lg:flex-row lg:items-center lg:justify-between lg:px-10">
        <div className="flex items-center gap-4">
          <Link to="/" className="text-xs font-semibold uppercase tracking-[0.16em] text-[#64748b]">
            {copy.app.backToPortal}
          </Link>
          <Link to="/workspaces" className="text-xs font-semibold uppercase tracking-[0.16em] text-[#64748b]">
            {language === 'zh' ? '工作区' : 'Workspaces'}
          </Link>
          <Link to="/admin" className="text-xs font-semibold uppercase tracking-[0.16em] text-[#64748b]">
            {language === 'zh' ? '管理' : 'Admin'}
          </Link>
          <h1 className="font-['Newsreader'] text-[1.9rem] leading-none tracking-[-0.05em] text-[#0f172a]">
            {copy.app.title}
          </h1>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <LanguageToggle
            language={language}
            labels={{ native: copy.common.languageNative, alt: copy.common.languageAlt }}
            onSelect={(nextLanguage) => {
              setManualLanguage(nextLanguage)
              setLanguage(nextLanguage)
            }}
          />
          <button
            type="button"
            onClick={() => {
              setLoading(true)
              void refreshDashboard(activeTaskUid)
                .then(() => {
                  setError(null)
                })
                .catch((cause) => {
                  setError(cause instanceof Error ? cause.message : copy.app.refreshFailed)
                })
                .finally(() => {
                  setLoading(false)
                })
            }}
            className="inline-flex items-center gap-2 rounded-xl bg-[#3556f5] px-3 py-2 text-sm font-semibold text-white"
          >
            <RefreshCcw className="h-4 w-4" />
            {copy.app.refresh}
          </button>
        </div>
      </header>

      <main
        id="app-main"
        className="mx-auto grid w-full max-w-[1500px] gap-3 px-5 py-4 sm:px-8 xl:grid-cols-[280px_300px_minmax(0,1fr)] xl:items-start lg:px-10"
      >
        <aside className="space-y-4 xl:sticky xl:top-6">
          <article className="rounded-[1.4rem] border border-[#e7e1d8] bg-white p-4">
            <div className="flex items-center justify-between gap-3">
              <h2 className="font-['Newsreader'] text-[1.8rem] leading-none tracking-[-0.045em] text-[#0f172a]">
                {copy.app.newTaskTitle}
              </h2>
              {hasWorkspaces ? (
                <span className="rounded-full border border-[#e7e1d8] bg-[#fbfaf8] px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.14em] text-[#64748b]">
                  {copy.app.workspace} {workspaces.length}
                </span>
              ) : null}
            </div>

            {hasWorkspaces ? (
              <form className="mt-4 space-y-3" onSubmit={handleCreateTask}>
                <label className="block">
                  <span className="block text-xs font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                    {copy.app.workspace}
                  </span>
                  <select
                    name="workspace_alias"
                    autoComplete="off"
                    value={workspaceAlias}
                    onChange={(event) => setWorkspaceAlias(event.target.value)}
                    className="mt-1.5 w-full rounded-xl border border-[#0f172a]/10 bg-[#faf7f1] px-3 py-2.5 text-sm outline-none transition-colors focus:border-[#3556f5]"
                  >
                    {workspaces.map((workspace) => (
                      <option key={workspace.alias} value={workspace.alias}>
                        {workspace.label}
                      </option>
                    ))}
                  </select>
                </label>

                <label className="block">
                  <span className="block text-xs font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                    {copy.app.inputClue}
                  </span>
                  <input
                    name="target_value"
                    autoComplete="off"
                    value={targetValue}
                    onChange={(event) => setTargetValue(event.target.value)}
                    placeholder={copy.app.placeholderAuto}
                    className="mt-1.5 w-full rounded-xl border border-[#0f172a]/10 bg-[#faf7f1] px-3 py-2.5 text-sm outline-none transition-colors focus:border-[#3556f5]"
                  />
                </label>

                <div className="rounded-xl border border-[#0f172a]/8 bg-[#faf7f1] px-3 py-3">
                  <div className="flex flex-wrap items-center gap-2">
                    {detectedInputMode !== 'empty' ? (
                      <>
                        <span className="rounded-full border border-[#d8d0c3] bg-white px-2.5 py-1 text-[11px] font-semibold uppercase tracking-[0.12em] text-[#475569]">
                          {copy.app.detectedAs}
                        </span>
                        <span className="text-sm font-semibold text-[#0f172a]">
                          {inputModeLabel(detectedInputMode, copy.app)}
                        </span>
                        <span className="text-sm text-[#64748b]">·</span>
                        <span className="text-sm text-[#475569]">
                          {inputModeNextStep(detectedInputMode, copy.app)}
                        </span>
                      </>
                    ) : (
                      <span className="text-sm text-[#64748b]">{copy.app.inputHelp}</span>
                    )}
                  </div>
                </div>

                <details className="group rounded-xl border border-[#e7e1d8] bg-white">
                  <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-3 py-2.5 text-sm font-semibold text-[#0f172a]">
                    <span>{copy.app.advancedOptions}</span>
                    <span className="text-[11px] uppercase tracking-[0.14em] text-[#64748b] group-open:hidden">
                      {qualityGateLabel(qualityGate, copy.app)}
                    </span>
                  </summary>
                  <div className="border-t border-[#f1ece3] px-3 py-3">
                    <div className="flex flex-wrap gap-2">
                      {qualityGateOptions.map((option) => (
                        <button
                          key={option}
                          type="button"
                          onClick={() => setQualityGate(option)}
                          className={`rounded-full border px-3 py-1.5 text-[11px] font-semibold uppercase tracking-[0.14em] transition-colors ${
                            qualityGate === option
                              ? 'border-[#3556f5]/20 bg-[#eef2ff] text-[#3556f5]'
                              : 'border-[#e7e1d8] bg-white text-[#64748b]'
                          }`}
                        >
                          {qualityGateLabel(option, copy.app)}
                        </button>
                      ))}
                    </div>
                    <label className="mt-3 inline-flex items-center gap-2 rounded-full border border-[#e7e1d8] bg-[#faf7f1] px-3 py-1.5 text-[11px] font-semibold uppercase tracking-[0.14em] text-[#64748b]">
                      <input
                        type="checkbox"
                        checked={retainArtifacts}
                        onChange={(event) => setRetainArtifacts(event.target.checked)}
                        className="h-3.5 w-3.5 rounded border-[#0f172a]/20 text-[#3556f5] focus:ring-[#3556f5]"
                      />
                      {copy.app.retainArtifactsShort}
                    </label>
                  </div>
                </details>

                <button
                  type="submit"
                  disabled={submitting || !workspaceAlias || !targetValue.trim()}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#0f172a] px-4 py-2.5 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-55"
                >
                  {submitting ? copy.app.submitting : copy.app.createTask}
                  <ArrowRight className="h-4 w-4" />
                </button>
              </form>
            ) : (
              <div className="mt-5 space-y-4">
                <div className="rounded-xl border border-[#d97706]/20 bg-[#fff7ed] px-4 py-4 text-sm text-[#9a3412]">
                  <p className="font-semibold text-[#7c2d12]">{copy.app.workspaceMissingTitle}</p>
                  <p className="mt-2">{copy.app.workspaceMissing}</p>
                </div>

                <form className="space-y-3" onSubmit={handleInitWorkspace}>
                  <div className="rounded-xl border border-[#0f172a]/8 bg-[#faf7f1] px-4 py-4">
                    <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#64748b]">
                      {copy.app.workspaceDetectedTitle}
                    </p>
                    <p className="mt-2 text-sm text-[#475569]">{copy.app.workspaceDetectedBody}</p>

                    {setupInfo?.detected_projects.length ? (
                      <div className="mt-4 space-y-2">
                        {setupInfo.detected_projects.map((candidate) => (
                          <article
                            key={`${candidate.project_root}-${candidate.back_root}`}
                            className="rounded-xl border border-[#e7e1d8] bg-white px-3 py-3"
                          >
                            <div className="flex items-start justify-between gap-3">
                              <div className="min-w-0">
                                <p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-[#64748b]">
                                  {copy.app.workspaceDetectedProject}
                                </p>
                                <h3 className="mt-1 truncate text-sm font-semibold text-[#0f172a]">
                                  {candidate.label}
                                </h3>
                              </div>
                              <button
                                type="button"
                                onClick={() =>
                                  applyWorkspaceCandidate(candidate, {
                                    setInitAliasName,
                                    setInitLabel,
                                    setInitBackRoot,
                                    setInitFrontRoot,
                                  })
                                }
                                className="inline-flex shrink-0 items-center justify-center rounded-lg border border-[#d8d0c3] bg-[#faf7f1] px-3 py-2 text-sm font-semibold text-[#0f172a]"
                              >
                                {copy.app.workspaceDetectedUse}
                              </button>
                            </div>

                            <div className="mt-3 space-y-2 text-[12px] text-[#475569]">
                              <p className="break-all">
                                <span className="font-semibold text-[#64748b]">{copy.app.workspaceDetectedBack}: </span>
                                {candidate.back_root}
                              </p>
                              {candidate.front_root ? (
                                <p className="break-all">
                                  <span className="font-semibold text-[#64748b]">{copy.app.workspaceDetectedFront}: </span>
                                  {candidate.front_root}
                                </p>
                              ) : null}
                            </div>
                          </article>
                        ))}
                      </div>
                    ) : (
                      <div className="mt-4 rounded-xl border border-dashed border-[#d8d0c3] bg-white px-4 py-4 text-sm text-[#64748b]">
                        {copy.app.workspaceDetectedEmpty}
                      </div>
                    )}
                  </div>

                  <div className="rounded-xl border border-[#0f172a]/8 bg-[#faf7f1] px-4 py-4">
                    <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#64748b]">
                      {copy.app.workspaceInitTitle}
                    </p>
                    <p className="mt-2 text-sm text-[#475569]">{copy.app.workspaceInitBody}</p>
                  </div>

                  <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-1">
                    <label className="block">
                      <span className="block text-xs font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                        {copy.app.workspaceInitAlias}
                      </span>
                      <input
                        autoComplete="off"
                        value={initAliasName}
                        onChange={(event) => setInitAliasName(event.target.value)}
                        className="mt-1.5 w-full rounded-xl border border-[#0f172a]/10 bg-[#faf7f1] px-3 py-2.5 text-sm outline-none transition-colors focus:border-[#3556f5]"
                        placeholder="main"
                      />
                    </label>

                    <label className="block">
                      <span className="block text-xs font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                        {copy.app.workspaceInitLabel}
                      </span>
                      <input
                        autoComplete="off"
                        value={initLabel}
                        onChange={(event) => setInitLabel(event.target.value)}
                        className="mt-1.5 w-full rounded-xl border border-[#0f172a]/10 bg-[#faf7f1] px-3 py-2.5 text-sm outline-none transition-colors focus:border-[#3556f5]"
                        placeholder={language === 'zh' ? '主工作区' : 'Main Workspace'}
                      />
                    </label>
                  </div>

                  <label className="block">
                    <span className="block text-xs font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                      {copy.app.workspaceInitBackRoot}
                    </span>
                    <input
                      autoComplete="off"
                      value={initBackRoot}
                      onChange={(event) => setInitBackRoot(event.target.value)}
                      className="mt-1.5 w-full rounded-xl border border-[#0f172a]/10 bg-[#faf7f1] px-3 py-2.5 text-sm outline-none transition-colors focus:border-[#3556f5]"
                      placeholder={setupInfo?.suggested_back_root ?? copy.app.workspaceInitBackHint}
                    />
                  </label>

                  <label className="block">
                    <span className="block text-xs font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                      {copy.app.workspaceInitFrontRoot}
                    </span>
                    <input
                      autoComplete="off"
                      value={initFrontRoot}
                      onChange={(event) => setInitFrontRoot(event.target.value)}
                      className="mt-1.5 w-full rounded-xl border border-[#0f172a]/10 bg-[#faf7f1] px-3 py-2.5 text-sm outline-none transition-colors focus:border-[#3556f5]"
                      placeholder={setupInfo?.suggested_front_root ?? copy.app.workspaceInitFrontHint}
                    />
                  </label>

                  <div className="space-y-2">
                    <label className="flex items-center gap-3 rounded-xl border border-[#0f172a]/8 bg-[#faf7f1] px-3 py-2.5 text-sm text-[#4b5563]">
                      <input
                        type="checkbox"
                        checked={initPortalVisible}
                        onChange={(event) => setInitPortalVisible(event.target.checked)}
                        className="h-4 w-4 rounded border-[#0f172a]/20 text-[#3556f5] focus:ring-[#3556f5]"
                      />
                      {copy.app.workspaceInitPortalVisible}
                    </label>

                    <label className="flex items-center gap-3 rounded-xl border border-[#0f172a]/8 bg-[#faf7f1] px-3 py-2.5 text-sm text-[#4b5563]">
                      <input
                        type="checkbox"
                        checked={initSetDefault}
                        onChange={(event) => setInitSetDefault(event.target.checked)}
                        className="h-4 w-4 rounded border-[#0f172a]/20 text-[#3556f5] focus:ring-[#3556f5]"
                      />
                      {copy.app.workspaceInitSetDefault}
                    </label>
                  </div>

                  <div className="rounded-xl border border-[#0f172a]/8 bg-[#faf7f1] px-4 py-4">
                    <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#64748b]">
                      {copy.app.workspaceInitConfigPath}
                    </p>
                    <p className="mt-3 break-all rounded-lg bg-white px-3 py-3 font-mono text-[12px] text-[#0f172a]">
                      {setupInfo?.alias_config_path ?? '--'}
                    </p>
                    <p className="mt-2 text-sm text-[#475569]">{copy.app.workspaceInitServerNote}</p>
                  </div>

                  <button
                    type="submit"
                    disabled={submitting || !initAliasName.trim() || !initBackRoot.trim()}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#0f172a] px-4 py-2.5 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-55"
                  >
                    {submitting ? copy.app.submitting : copy.app.workspaceInitSubmit}
                    <ArrowRight className="h-4 w-4" />
                  </button>
                </form>
              </div>
            )}

            {actionError ? (
              <div
                className="mt-4 rounded-xl border border-[#d97706]/20 bg-[#fff7ed] px-4 py-3 text-sm text-[#9a3412]"
                aria-live="polite"
              >
                {actionError}
              </div>
            ) : null}

            {actionSuccess ? (
              <div
                className="mt-4 rounded-xl border border-[#0f766e]/20 bg-[#ecfdf5] px-4 py-3 text-sm text-[#0f766e]"
                aria-live="polite"
              >
                {actionSuccess}
              </div>
            ) : null}
          </article>
        </aside>

        <section className="rounded-[1.4rem] border border-[#e7e1d8] bg-white p-4">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <h2 className="font-['Newsreader'] text-[1.8rem] leading-none tracking-[-0.045em] text-[#0f172a]">
                {copy.app.recentTasks}
              </h2>
              <p className="mt-1 text-sm text-[#94a3b8]">{tasks.length} {copy.app.taskCount}</p>
            </div>
            <button
              type="button"
              onClick={() => void handlePurgeFinished()}
              disabled={submitting || !hasFinishedTasks}
              className="inline-flex items-center justify-center rounded-lg border border-[#d8d0c3] bg-[#faf7f1] px-3 py-2 text-sm font-semibold text-[#0f172a] disabled:cursor-not-allowed disabled:opacity-55"
            >
              {copy.app.clearFinished}
            </button>
          </div>

          <div className="mt-5 space-y-3">
            {tasks.map((task) => (
              <TaskRailCard
                key={task.uid}
                task={task}
                isSelected={task.uid === activeTaskUid}
                language={language}
                copy={copy.app}
                inputCopy={copy.app}
                onDelete={(taskUid) => void handleDeleteTask(taskUid)}
                deleting={submitting}
              />
            ))}

            {!loading && tasks.length === 0 ? (
              <div className="rounded-lg border border-dashed border-[#d8d0c3] bg-[#fbfaf8] px-5 py-8 text-center text-sm text-[#64748b]">
                {copy.app.noTasks}
              </div>
            ) : null}
          </div>
        </section>

        <section className="rounded-xl border border-[#e7e1d8] bg-white p-4">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <h2 className="font-['Newsreader'] text-[1.8rem] leading-none tracking-[-0.045em] text-[#0f172a]">
                {selectedTask
                  ? `${taskKindLabel(selectedTask.task_kind, copy.app)} · ${selectedTask.uid}`
                  : copy.app.selectTask}
              </h2>
              {selectedTask ? (
                <p className="mt-1 text-sm text-[#94a3b8]">{taskInputSummary(selectedTask, copy.app)}</p>
              ) : null}
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {loading ? <span className="text-sm text-[#64748b]">{copy.common.refreshing}</span> : null}
              {!loading && error ? <span className="text-sm text-[#9a3412]">{error}</span> : null}
              {selectedTask ? (
                <span className={`rounded-md border px-2 py-1 text-[10px] font-semibold uppercase tracking-[0.12em] ${statusClasses(selectedTask.status)}`}>
                  {taskStatusLabel(selectedTask.status, copy.app)}
                </span>
              ) : null}
              {selectedTask?.status === 'failed' ? (
                <button
                  type="button"
                  onClick={handleRetry}
                  disabled={submitting}
                  className="inline-flex items-center gap-2 rounded-lg bg-[#3556f5] px-3 py-2 text-sm font-semibold text-white disabled:opacity-50"
                >
                  <RefreshCcw className="h-4 w-4" />
                  {copy.app.retry}
                </button>
              ) : null}
              {selectedTask ? (
                <button
                  type="button"
                  onClick={() => void handleDeleteTask(selectedTask.uid)}
                  disabled={submitting || selectedTask.is_active}
                  className="inline-flex items-center gap-2 rounded-lg border border-[#d8d0c3] bg-white px-3 py-2 text-sm font-semibold text-[#0f172a] disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {copy.app.deleteTask}
                </button>
              ) : null}
            </div>
          </div>

          {selectedTask ? (
            <div className="mt-6 space-y-5">
              {selectedTask.warning_summary ? (
                <details className="rounded-lg border border-[#e9d7b8] bg-[#fffaf2] px-4 py-3 text-sm text-[#9a3412]">
                  <summary className="cursor-pointer list-none font-semibold">{copy.app.warningSummary}</summary>
                  <p className="mt-3 leading-7">{selectedTask.warning_summary}</p>
                </details>
              ) : null}

              {visibleTaskError ? (
                <div className="rounded-lg border border-[#efc5c5] bg-[#fff5f5] px-4 py-3 text-sm text-[#991b1b]">
                  {copy.app.error} {visibleTaskError}
                </div>
              ) : null}

              <div className="rounded-xl border border-[#d7deff] bg-[#fbfcff] p-4">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-[0.24em] text-[#3556f5]">
                      {copy.app.deliveryFiles}
                    </p>
                    <h3 className="mt-3 text-[1.8rem] font-semibold tracking-[-0.04em] text-[#0f172a]">
                      {workbookArtifacts.length > 0 ? copy.app.deliveryReady : copy.app.deliveryPending}
                    </h3>
                  </div>
                  <div className="rounded-md border border-[#d7deff] bg-white px-2.5 py-1 text-[11px] font-semibold uppercase tracking-[0.12em] text-[#3556f5]">
                    {workbookArtifacts.length} {copy.app.files}
                  </div>
                </div>

                <div className="mt-5 space-y-3">
                  {workbookArtifacts.length > 0 ? (
                    workbookArtifacts.map((artifact) => (
                      <article
                        key={`${artifact.task_id}-${artifact.artifact_name}`}
                        className="flex flex-col gap-4 rounded-lg border border-[#e7e1d8] bg-white px-4 py-4 sm:flex-row sm:items-center sm:justify-between"
                      >
                        <div>
                          <h4 className="text-lg font-semibold tracking-[-0.03em] text-[#0f172a]">
                            {artifact.file_name}
                          </h4>
                          <p className="mt-1 text-sm text-[#475569]">
                            {formatSize(artifact.size_bytes)} · {artifact.content_type}
                          </p>
                        </div>
                        <a
                          href={artifact.download_url}
                          className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#3556f5] px-3 py-2 text-sm font-semibold text-white"
                        >
                          <FileDown className="h-4 w-4" />
                          {copy.app.downloadWorkbook}
                        </a>
                      </article>
                    ))
                  ) : (
                    <div className="rounded-lg border border-dashed border-[#d8d0c3] bg-[#fbfaf8] px-4 py-5 text-sm text-[#475569]">
                      {selectedTask.task_kind === 'scan' ? copy.app.deliveryAwaitScan : copy.app.deliveryWaiting}
                    </div>
                  )}
                </div>
              </div>

              <div className="flex flex-wrap gap-2">
                <span className="rounded-md border border-[#e7e1d8] bg-[#fbfaf8] px-2.5 py-1 text-[11px] font-semibold uppercase tracking-[0.12em] text-[#475569]">
                  {copy.app.taskWorkspace} {selectedTask.workspace_label}
                </span>
                <span className="rounded-md border border-[#e7e1d8] bg-[#fbfaf8] px-2.5 py-1 text-[11px] font-semibold uppercase tracking-[0.12em] text-[#475569]">
                  {copy.app.taskTarget} {taskInputSummary(selectedTask, copy.app)}
                </span>
                {progressText ? (
                  <span className="rounded-md border border-[#e7e1d8] bg-[#fbfaf8] px-2.5 py-1 text-[11px] font-semibold uppercase tracking-[0.12em] text-[#475569]">
                    {copy.app.progress} {progressText}
                  </span>
                ) : null}
              </div>

              {selectedCandidate ? (
                <div className="rounded-lg border border-[#e7e1d8] bg-[#fbfaf8] px-4 py-4">
                  <p className="text-[11px] font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                    {copy.app.selectedCandidate}
                  </p>
                  <p className="mt-2 text-base font-semibold text-[#0f172a]">
                    {readCandidateValue(selectedCandidate, 'method')} {readCandidateValue(selectedCandidate, 'path')}
                  </p>
                </div>
              ) : null}

              {selectedTask.task_kind === 'scan' && selectedTask.scan_candidates.length > 0 ? (
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <p className="text-xs font-semibold uppercase tracking-[0.28em] text-[#64748b]">
                      {selectedTask.target_mode === 'package'
                        ? copy.app.candidateReviewPackage
                        : selectedTask.target_mode === 'path'
                          ? copy.app.candidateReviewPath
                          : copy.app.candidateReviewApi}
                    </p>
                    <span className="text-sm text-[#64748b]">
                      {selectedTask.scan_candidates.length} {copy.app.candidates}
                    </span>
                  </div>

                  {selectedTask.scan_candidates.map((candidate, index) => (
                    <article
                      key={`${selectedTask.uid}-${index}`}
                      className="rounded-lg border border-[#e7e1d8] bg-[#fbfaf8] p-4"
                    >
                      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                        <div className="min-w-0">
                          <p className="text-[11px] font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                            {copy.app.candidateLabel} {index + 1}
                          </p>
                          <h3 className="mt-2 text-lg font-semibold tracking-[-0.03em] text-[#0f172a]">
                            {readCandidateValue(candidate, 'method')} {readCandidateValue(candidate, 'path')}
                          </h3>
                          <p className="mt-2 text-sm leading-7 text-[#475569]">
                            {readCandidateValue(candidate, 'summary') || copy.app.noSummary}
                          </p>
                          <p className="mt-3 text-xs uppercase tracking-[0.18em] text-[#64748b]">
                            {readCandidateValue(candidate, 'controller_class')} · {readCandidateValue(candidate, 'controller_method')} ·{' '}
                            {readCandidateValue(candidate, 'confidence') || 'UNKNOWN'}
                          </p>
                        </div>
                        <button
                          type="button"
                          disabled={selectedTask.status !== 'completed' || submitting}
                          onClick={() => void handleGenerate(index + 1)}
                          className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#3556f5] px-3 py-2 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          {copy.app.generate}
                          <ArrowRight className="h-4 w-4" />
                        </button>
                      </div>
                    </article>
                  ))}
                </div>
              ) : null}

              <details className="rounded-lg border border-[#e7e1d8] bg-[#fbfaf8] px-4 py-4">
                <summary className="flex cursor-pointer list-none flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#64748b]">
                      {copy.app.progress}
                    </p>
                    <h3 className="mt-1.5 text-base font-semibold text-[#0f172a]">
                      {copy.app.taskFlow}
                    </h3>
                  </div>
                  <span className="text-sm text-[#64748b]">{progressText || copy.app.pending}</span>
                </summary>

                <div className="mt-4 flex flex-wrap gap-2">
                  {selectedTask.progress_steps.map((step) => (
                    <span
                      key={step.name}
                      className={`rounded-md border px-2.5 py-1 text-[11px] font-semibold uppercase tracking-[0.12em] ${stepClasses(step.status)}`}
                    >
                      {step.name} · {step.status}
                    </span>
                  ))}
                </div>
              </details>

              {selectedTask.task_kind === 'generate' ? (
                <>
                  <details className="rounded-lg border border-[#e7e1d8] bg-[#fbfaf8] px-4 py-4">
                    <summary className="flex cursor-pointer list-none flex-wrap items-center justify-between gap-3">
                      <div>
                        <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#64748b]">
                          {copy.app.reviewEyebrow}
                        </p>
                        <h3 className="mt-1.5 text-base font-semibold text-[#0f172a]">
                          {copy.app.reviewTitle}
                        </h3>
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm text-[#64748b]">{reviewSummaryText}</span>
                        <button
                          type="button"
                          onClick={(event) => {
                            event.preventDefault()
                            void handleReview()
                          }}
                          disabled={submitting}
                          className="inline-flex items-center justify-center gap-2 rounded-lg border border-[#d8d0c3] bg-white px-3 py-2 text-sm font-semibold text-[#0f172a] disabled:cursor-not-allowed disabled:opacity-55"
                        >
                          {copy.app.runReview}
                        </button>
                        <button
                          type="button"
                          onClick={(event) => {
                            event.preventDefault()
                            void handleRepair()
                          }}
                          disabled={submitting || !hasRepairableFindings}
                          className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#3556f5] px-3 py-2 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-55"
                        >
                          {copy.app.runRepair}
                        </button>
                      </div>
                    </summary>

                    {reviewReport ? (
                      <div className="mt-4 space-y-3">
                        <div className="flex flex-wrap gap-2">
                          <span className="rounded-full border border-[#0f172a]/8 bg-white px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.18em] text-[#475569]">
                            {copy.app.reviewStatus} {reviewReport.status}
                          </span>
                          <span className="rounded-full border border-[#0f172a]/8 bg-white px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.18em] text-[#475569]">
                            {copy.app.reviewErrors} {reviewReport.summary.errors}
                          </span>
                          <span className="rounded-full border border-[#0f172a]/8 bg-white px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.18em] text-[#475569]">
                            {copy.app.reviewWarnings} {reviewReport.summary.warnings}
                          </span>
                        </div>

                        <div className="space-y-3">
                          {reviewReport.findings.slice(0, 6).map((finding, index) => (
                            <article key={`${finding.code}-${index}`} className="rounded-lg border border-[#e7e1d8] bg-white px-4 py-4">
                              <div className="flex flex-wrap items-center gap-2">
                                <span className="rounded-md border border-[#e7e1d8] bg-[#fbfaf8] px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.12em] text-[#475569]">
                                  {finding.severity}
                                </span>
                                <span className="text-[11px] font-semibold uppercase tracking-[0.18em] text-[#64748b]">
                                  {finding.code}
                                </span>
                                {finding.repairable ? (
                                  <span className="rounded-md border border-[#b9e5d3] bg-[#f3fbf7] px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.12em] text-[#0f766e]">
                                    {copy.app.repairable}
                                  </span>
                                ) : null}
                              </div>
                              <p className="mt-3 text-sm leading-7 text-[#0f172a]">{finding.message}</p>
                              {finding.path ? (
                                <p className="mt-2 break-all font-mono text-[12px] text-[#64748b]">{finding.path}</p>
                              ) : null}
                            </article>
                          ))}
                        </div>

                        {selectedTask.repair_report ? (
                          <div className="rounded-lg border border-[#d7deff] bg-[#f7f9ff] px-4 py-4 text-sm text-[#1e3a8a]">
                            {copy.app.repairApplied} {selectedTask.repair_report.applied_repairs.length}
                          </div>
                        ) : null}
                      </div>
                    ) : (
                      <div className="mt-4 rounded-lg border border-dashed border-[#d8d0c3] bg-white px-4 py-5 text-sm text-[#64748b]">
                        {copy.app.reviewEmpty}
                      </div>
                    )}
                  </details>

                  <details className="rounded-lg border border-[#e7e1d8] bg-[#fbfaf8] px-4 py-4">
                    <summary className="flex cursor-pointer list-none flex-wrap items-center justify-between gap-3">
                      <div>
                        <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#64748b]">
                          {copy.app.feedbackEyebrow}
                        </p>
                        <h3 className="mt-1.5 text-base font-semibold text-[#0f172a]">
                          {copy.app.feedbackTitle}
                        </h3>
                      </div>
                      <span className="text-sm text-[#64748b]">{feedbackSummaryText}</span>
                    </summary>

                    <form className="mt-4 space-y-3" onSubmit={handleSubmitFeedback}>
                      <div className="grid gap-3 sm:grid-cols-2">
                        <label className="block">
                          <span className="block text-xs font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                            {copy.app.feedbackCategory}
                          </span>
                          <select
                            value={feedbackCategory}
                            onChange={(event) => setFeedbackCategory(event.target.value)}
                            className="mt-1.5 w-full rounded-lg border border-[#d8d0c3] bg-white px-3 py-2.5 text-sm outline-none transition-colors focus:border-[#3556f5]"
                          >
                            <option value="quality">{copy.app.feedbackCategoryQuality}</option>
                            <option value="mapping">{copy.app.feedbackCategoryMapping}</option>
                            <option value="wording">{copy.app.feedbackCategoryWording}</option>
                            <option value="delivery">{copy.app.feedbackCategoryDelivery}</option>
                          </select>
                        </label>
                        <label className="block">
                          <span className="block text-xs font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                            {copy.app.feedbackSeverity}
                          </span>
                          <select
                            value={feedbackSeverity}
                            onChange={(event) => setFeedbackSeverity(event.target.value)}
                            className="mt-1.5 w-full rounded-lg border border-[#d8d0c3] bg-white px-3 py-2.5 text-sm outline-none transition-colors focus:border-[#3556f5]"
                          >
                            <option value="low">{copy.app.feedbackSeverityLow}</option>
                            <option value="medium">{copy.app.feedbackSeverityMedium}</option>
                            <option value="high">{copy.app.feedbackSeverityHigh}</option>
                          </select>
                        </label>
                      </div>

                      <label className="block">
                        <span className="block text-xs font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                          {copy.app.feedbackSummary}
                        </span>
                        <input
                          value={feedbackSummary}
                          onChange={(event) => setFeedbackSummary(event.target.value)}
                          className="mt-1.5 w-full rounded-lg border border-[#d8d0c3] bg-white px-3 py-2.5 text-sm outline-none transition-colors focus:border-[#3556f5]"
                          placeholder={copy.app.feedbackSummaryPlaceholder}
                        />
                      </label>

                      <label className="block">
                        <span className="block text-xs font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                          {copy.app.feedbackDetail}
                        </span>
                        <textarea
                          value={feedbackDetail}
                          onChange={(event) => setFeedbackDetail(event.target.value)}
                          rows={4}
                          className="mt-1.5 w-full rounded-lg border border-[#d8d0c3] bg-white px-3 py-2.5 text-sm outline-none transition-colors focus:border-[#3556f5]"
                          placeholder={copy.app.feedbackDetailPlaceholder}
                        />
                      </label>

                      <button
                        type="submit"
                        disabled={submitting || !feedbackSummary.trim()}
                        className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#0f172a] px-4 py-2.5 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-55"
                      >
                        {copy.app.submitFeedback}
                      </button>
                    </form>

                    <div className="mt-4 space-y-3">
                      {feedbackItems.length > 0 ? (
                        feedbackItems.map((item) => (
                          <article key={item.id} className="rounded-lg border border-[#e7e1d8] bg-white px-4 py-4">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="rounded-md border border-[#e7e1d8] bg-[#fbfaf8] px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.12em] text-[#475569]">
                                {item.category}
                              </span>
                              <span className="rounded-md border border-[#e7e1d8] bg-[#fbfaf8] px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.12em] text-[#475569]">
                                {item.severity}
                              </span>
                            </div>
                            <p className="mt-3 text-sm font-semibold text-[#0f172a]">{item.summary}</p>
                            {item.detail ? (
                              <p className="mt-2 text-sm leading-7 text-[#475569]">{item.detail}</p>
                            ) : null}
                            <p className="mt-2 text-[12px] text-[#64748b]">
                              {formatPortalTime(language, item.created_at, copy.app.pending)}
                            </p>
                          </article>
                        ))
                      ) : (
                        <div className="rounded-lg border border-dashed border-[#d8d0c3] bg-white px-4 py-5 text-sm text-[#64748b]">
                          {copy.app.feedbackEmpty}
                        </div>
                      )}
                    </div>
                  </details>
                </>
              ) : null}

              <details className="rounded-lg border border-[#e7e1d8] bg-[#fbfaf8] px-4 py-4">
                <summary className="flex cursor-pointer list-none flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#64748b]">
                      {copy.app.taskMeta}
                    </p>
                    <h3 className="mt-1.5 text-base font-semibold text-[#0f172a]">
                      {copy.app.taskDetails}
                    </h3>
                  </div>
                  <span className="text-sm text-[#64748b]">
                    {copy.app.updatedAt} {formatPortalTime(language, selectedTask.updated_at, copy.app.pending)}
                  </span>
                </summary>

                <div className="mt-4 space-y-3">
                  {technicalArtifacts.length > 0 ? (
                    <div className="space-y-3">
                      <p className="text-xs font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                        {copy.app.technicalArtifacts}
                      </p>
                      {technicalArtifacts.map((artifact) => (
                        <article key={`${artifact.task_id}-${artifact.artifact_name}`} className="flex flex-col gap-3 rounded-lg border border-[#e7e1d8] bg-white p-4 sm:flex-row sm:items-center sm:justify-between">
                          <div>
                            <p className="text-[11px] font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                              {artifact.artifact_name}
                            </p>
                            <h4 className="mt-2 text-base font-semibold tracking-[-0.03em] text-[#0f172a]">
                              {artifact.file_name}
                            </h4>
                            <p className="mt-1 text-sm text-[#475569]">
                              {formatSize(artifact.size_bytes)} · {artifact.content_type}
                            </p>
                          </div>
                          <a
                            href={artifact.download_url}
                            className="inline-flex items-center justify-center gap-2 rounded-lg border border-[#d8d0c3] bg-[#fbfaf8] px-3 py-2 text-sm font-semibold text-[#0f172a]"
                          >
                            <FileDown className="h-4 w-4" />
                            {copy.app.download}
                          </a>
                        </article>
                      ))}
                    </div>
                  ) : (
                    <div className="rounded-lg border border-dashed border-[#d8d0c3] bg-white px-4 py-5 text-sm text-[#64748b]">
                      {copy.app.technicalEmpty}
                    </div>
                  )}

                  <div className="grid gap-3 md:grid-cols-2">
                    <RuntimeFact label={copy.app.createdAt} value={formatPortalTime(language, selectedTask.created_at, copy.app.pending)} />
                    <RuntimeFact label={copy.app.updatedAt} value={formatPortalTime(language, selectedTask.updated_at, copy.app.pending)} />
                    <RuntimeFact
                      label={copy.app.expiresAt}
                      value={selectedTask.expires_at ? formatPortalTime(language, selectedTask.expires_at, copy.app.pending) : copy.app.pending}
                    />
                    <RuntimeFact label={copy.app.stateDir} value={selectedTask.run_dir ?? '--'} mono />
                  </div>
                </div>
              </details>
            </div>
          ) : (
            <div className="mt-8 rounded-lg border border-dashed border-[#d8d0c3] bg-[#fbfaf8] px-6 py-10 text-center">
              <AlertCircle className="mx-auto h-8 w-8 text-[#94a3b8]" />
              <p className="mt-4 text-base text-[#64748b]">{copy.app.pickTaskHint}</p>
            </div>
          )}
        </section>
      </main>
    </div>
  )
}
