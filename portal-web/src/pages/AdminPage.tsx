import { Activity, ArrowRight, Database, FolderOpen, ShieldCheck } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { LanguageToggle } from '../components/LanguageToggle'
import { portalApi } from '../lib/api'
import { detectBrowserLanguage } from '../lib/i18n'
import type { PortalAdmin, PortalCapabilityCommand, UiLanguage } from '../lib/types'

const copy = {
  zh: {
    title: '管理面板',
    subtitle: '这里只放运行状态、Doctor 诊断和 CLI 能力矩阵。',
    backHome: '门户首页',
    openApp: '进入工作台',
    workspaces: '工作区',
    admin: '管理',
    loading: '正在读取管理状态…',
    loadFailed: '读取管理状态失败。',
    runtime: '运行状态',
    worker: 'Worker',
    queue: '队列',
    ttl: '过期秒数',
    doctor: 'Doctor',
    ok: '正常',
    warn: '需关注',
    fail: '故障',
    unknown: '未知',
    stateDir: '状态目录',
    artifactRoot: '产物目录',
    checks: '检查项',
    suggestions: '建议动作',
    noSuggestions: '当前没有额外建议。',
    capabilities: '能力矩阵',
    commandCount: '命令数',
    leafCount: '可执行命令',
    globalOptions: '全局参数',
    noChecks: '没有可展示的检查项。',
    noCommands: '没有可展示的命令。',
  },
  en: {
    title: 'Admin',
    subtitle: 'Runtime, doctor diagnostics, and the live CLI capability matrix.',
    backHome: 'Portal',
    openApp: 'Open app',
    workspaces: 'Workspaces',
    admin: 'Admin',
    loading: 'Loading admin state…',
    loadFailed: 'Failed to load admin state.',
    runtime: 'Runtime',
    worker: 'Worker',
    queue: 'Queue',
    ttl: 'TTL seconds',
    doctor: 'Doctor',
    ok: 'OK',
    warn: 'Warn',
    fail: 'Fail',
    unknown: 'Unknown',
    stateDir: 'State dir',
    artifactRoot: 'Artifact root',
    checks: 'Checks',
    suggestions: 'Next steps',
    noSuggestions: 'No additional actions suggested.',
    capabilities: 'Capability matrix',
    commandCount: 'Commands',
    leafCount: 'Leaf commands',
    globalOptions: 'Global options',
    noChecks: 'No checks available.',
    noCommands: 'No commands available.',
  },
} as const

function flattenCommands(commands: PortalCapabilityCommand[]): PortalCapabilityCommand[] {
  return commands.flatMap((command) => [command, ...flattenCommands(command.subcommands)])
}

function doctorLabel(language: UiLanguage, status: string | undefined) {
  const text = copy[language]
  if (status === 'pass') {
    return text.ok
  }
  if (status === 'warn') {
    return text.warn
  }
  if (status === 'fail') {
    return text.fail
  }
  return text.unknown
}

function doctorTone(status: string | undefined) {
  if (status === 'pass') {
    return 'border-[#0f766e]/18 bg-[#ecfdf5] text-[#0f766e]'
  }
  if (status === 'warn') {
    return 'border-[#d97706]/18 bg-[#fff7ed] text-[#b45309]'
  }
  if (status === 'fail') {
    return 'border-[#dc2626]/18 bg-[#fef2f2] text-[#991b1b]'
  }
  return 'border-[#0f172a]/8 bg-[#faf7f1] text-[#475569]'
}

export function AdminPage() {
  const [language, setLanguage] = useState<UiLanguage>(detectBrowserLanguage())
  const [manualLanguage, setManualLanguage] = useState<UiLanguage | null>(null)
  const [admin, setAdmin] = useState<PortalAdmin | null>(null)
  const [error, setError] = useState<string | null>(null)
  const text = copy[language]

  useEffect(() => {
    let cancelled = false

    const load = async () => {
      try {
        const payload = await portalApi.getAdmin()
        if (cancelled) {
          return
        }
        setAdmin(payload)
        if (!manualLanguage) {
          setLanguage(payload.ui_language)
        }
        setError(null)
      } catch (cause) {
        if (!cancelled) {
          setError(cause instanceof Error ? cause.message : text.loadFailed)
        }
      }
    }

    void load()
    return () => {
      cancelled = true
    }
  }, [manualLanguage, text.loadFailed])

  useEffect(() => {
    document.documentElement.lang = language === 'zh' ? 'zh-CN' : 'en'
  }, [language])

  const doctorReport = (admin?.doctor_report ?? {}) as {
    status?: string
    checks?: Array<{ name?: string; path?: string; status?: string }>
    suggestions?: string[]
    default_alias?: string | null
  }
  const checks = Array.isArray(doctorReport.checks) ? doctorReport.checks : []
  const suggestions = Array.isArray(doctorReport.suggestions) ? doctorReport.suggestions : []
  const flatCommands = useMemo(() => flattenCommands(admin?.capabilities.commands ?? []), [admin?.capabilities.commands])
  const leafCommands = flatCommands.filter((item) => item.leaf)

  return (
    <div className="min-h-screen bg-[#f7f5f1] text-[#0f172a]">
      <header className="mx-auto flex w-full max-w-[1320px] flex-col gap-4 border-b border-[#e7e1d8] px-5 py-4 sm:px-8 lg:flex-row lg:items-center lg:justify-between lg:px-10">
        <div className="flex flex-wrap items-center gap-3">
          <Link to="/" className="text-xs font-semibold uppercase tracking-[0.16em] text-[#64748b]">
            {text.backHome}
          </Link>
          <Link to="/workspaces" className="text-xs font-semibold uppercase tracking-[0.16em] text-[#64748b]">
            {text.workspaces}
          </Link>
          <h1 className="font-['Newsreader'] text-[1.9rem] leading-none tracking-[-0.05em] text-[#0f172a]">
            {text.title}
          </h1>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <LanguageToggle
            language={language}
            labels={{ native: language === 'zh' ? '中文' : '中文', alt: 'EN' }}
            onSelect={(nextLanguage) => {
              setManualLanguage(nextLanguage)
              setLanguage(nextLanguage)
            }}
          />
          <Link
            to="/app"
            className="inline-flex items-center gap-2 rounded-xl bg-[#3556f5] px-4 py-2 text-sm font-semibold text-white"
          >
            {text.openApp}
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-[1320px] flex-col gap-4 px-5 py-5 sm:px-8 lg:px-10">
        <section className="rounded-[1.75rem] border border-[#e7e1d8] bg-white p-5">
          <p className="text-xs font-semibold uppercase tracking-[0.24em] text-[#64748b]">{text.admin}</p>
          <h2 className="mt-3 font-['Newsreader'] text-[2.6rem] leading-none tracking-[-0.05em] text-[#0f172a]">
            {text.title}
          </h2>
          <p className="mt-3 max-w-3xl text-sm leading-7 text-[#475569]">{text.subtitle}</p>
          {error ? <p className="mt-4 rounded-xl border border-[#fecaca] bg-[#fff5f5] px-4 py-3 text-sm text-[#991b1b]">{error}</p> : null}
          {!admin && !error ? <p className="mt-4 text-sm text-[#64748b]">{text.loading}</p> : null}
        </section>

        <section className="grid gap-4 lg:grid-cols-4">
          <article className="rounded-[1.5rem] border border-[#e7e1d8] bg-white p-5">
            <div className="flex items-center gap-3 text-[#3556f5]">
              <ShieldCheck className="h-5 w-5" />
              <span className="text-xs font-semibold uppercase tracking-[0.2em] text-[#64748b]">{text.doctor}</span>
            </div>
            <p className={`mt-4 inline-flex rounded-full border px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em] ${doctorTone(doctorReport.status)}`}>
              {doctorLabel(language, doctorReport.status)}
            </p>
          </article>

          <article className="rounded-[1.5rem] border border-[#e7e1d8] bg-white p-5">
            <div className="flex items-center gap-3 text-[#3556f5]">
              <Activity className="h-5 w-5" />
              <span className="text-xs font-semibold uppercase tracking-[0.2em] text-[#64748b]">{text.worker}</span>
            </div>
            <p className="mt-4 text-lg font-semibold text-[#0f172a]">{admin?.worker_alive ? text.ok : text.fail}</p>
          </article>

          <article className="rounded-[1.5rem] border border-[#e7e1d8] bg-white p-5">
            <div className="flex items-center gap-3 text-[#3556f5]">
              <Database className="h-5 w-5" />
              <span className="text-xs font-semibold uppercase tracking-[0.2em] text-[#64748b]">{text.queue}</span>
            </div>
            <p className="mt-4 text-lg font-semibold text-[#0f172a]">{admin?.queue_depth ?? 0}</p>
          </article>

          <article className="rounded-[1.5rem] border border-[#e7e1d8] bg-white p-5">
            <div className="flex items-center gap-3 text-[#3556f5]">
              <FolderOpen className="h-5 w-5" />
              <span className="text-xs font-semibold uppercase tracking-[0.2em] text-[#64748b]">{text.ttl}</span>
            </div>
            <p className="mt-4 text-lg font-semibold text-[#0f172a]">{admin?.artifact_ttl_seconds ?? 0}</p>
          </article>
        </section>

        <section className="grid gap-4 xl:grid-cols-[0.95fr_1.05fr]">
          <article className="rounded-[1.5rem] border border-[#e7e1d8] bg-white p-5">
            <div className="flex items-center justify-between gap-3">
              <h3 className="font-['Newsreader'] text-[1.9rem] leading-none tracking-[-0.04em] text-[#0f172a]">
                {text.checks}
              </h3>
              <span className="rounded-full border border-[#e7e1d8] bg-[#faf7f1] px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.16em] text-[#64748b]">
                {checks.length}
              </span>
            </div>

            <div className="mt-4 grid gap-3">
              {checks.length === 0 ? <p className="text-sm text-[#64748b]">{text.noChecks}</p> : null}
              {checks.map((item) => (
                <article key={`${item.name}-${item.path}`} className="rounded-xl border border-[#e7e1d8] bg-[#faf7f1] px-4 py-4">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className={`rounded-full border px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.16em] ${doctorTone(item.status)}`}>
                      {doctorLabel(language, item.status)}
                    </span>
                    <p className="text-sm font-semibold text-[#0f172a]">{item.name ?? text.unknown}</p>
                  </div>
                  {item.path ? <p className="mt-2 break-all text-[12px] text-[#64748b]">{item.path}</p> : null}
                </article>
              ))}
            </div>
          </article>

          <div className="grid gap-4">
            <article className="rounded-[1.5rem] border border-[#e7e1d8] bg-white p-5">
              <h3 className="font-['Newsreader'] text-[1.9rem] leading-none tracking-[-0.04em] text-[#0f172a]">
                {text.suggestions}
              </h3>
              <div className="mt-4 grid gap-3">
                {suggestions.length === 0 ? <p className="text-sm text-[#64748b]">{text.noSuggestions}</p> : null}
                {suggestions.map((item) => (
                  <article key={item} className="rounded-xl border border-[#e7e1d8] bg-[#faf7f1] px-4 py-4 text-sm leading-7 text-[#475569]">
                    {item}
                  </article>
                ))}
              </div>
            </article>

            <article className="rounded-[1.5rem] border border-[#e7e1d8] bg-white p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h3 className="font-['Newsreader'] text-[1.9rem] leading-none tracking-[-0.04em] text-[#0f172a]">
                  {text.capabilities}
                </h3>
                <div className="flex flex-wrap gap-2 text-[11px] font-semibold uppercase tracking-[0.16em] text-[#64748b]">
                  <span className="rounded-full border border-[#e7e1d8] bg-[#faf7f1] px-3 py-1">{text.commandCount} {admin?.capabilities.commands.length ?? 0}</span>
                  <span className="rounded-full border border-[#e7e1d8] bg-[#faf7f1] px-3 py-1">{text.leafCount} {leafCommands.length}</span>
                  <span className="rounded-full border border-[#e7e1d8] bg-[#faf7f1] px-3 py-1">{text.globalOptions} {admin?.capabilities.global_options.length ?? 0}</span>
                </div>
              </div>

              <div className="mt-4 grid gap-3">
                {leafCommands.length === 0 ? <p className="text-sm text-[#64748b]">{text.noCommands}</p> : null}
                {leafCommands.map((command) => (
                  <article key={command.command} className="rounded-xl border border-[#e7e1d8] bg-[#faf7f1] px-4 py-4">
                    <div className="flex flex-wrap items-center gap-2">
                      <code className="rounded-md bg-white px-2 py-1 text-[12px] font-semibold text-[#0f172a]">{command.command}</code>
                      <span className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#64748b]">
                        {command.arguments.length} args
                      </span>
                    </div>
                    {command.help ? <p className="mt-2 text-sm leading-7 text-[#475569]">{command.help}</p> : null}
                  </article>
                ))}
              </div>
            </article>
          </div>
        </section>

        <section className="grid gap-4 lg:grid-cols-2">
          <article className="rounded-[1.5rem] border border-[#e7e1d8] bg-white p-5">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#64748b]">{text.stateDir}</p>
            <p className="mt-3 break-all text-sm leading-7 text-[#475569]">{admin?.state_dir ?? '-'}</p>
          </article>
          <article className="rounded-[1.5rem] border border-[#e7e1d8] bg-white p-5">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#64748b]">{text.artifactRoot}</p>
            <p className="mt-3 break-all text-sm leading-7 text-[#475569]">{admin?.artifact_root ?? '-'}</p>
          </article>
        </section>
      </main>
    </div>
  )
}
