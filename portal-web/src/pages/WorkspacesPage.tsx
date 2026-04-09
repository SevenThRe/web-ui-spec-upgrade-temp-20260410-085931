import { ArrowRight, Eye, EyeOff, FolderTree, Star } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { LanguageToggle } from '../components/LanguageToggle'
import { portalApi } from '../lib/api'
import { detectBrowserLanguage } from '../lib/i18n'
import type { PortalWorkspaceSetup, UiLanguage, WorkspaceProfile } from '../lib/types'

const copy = {
  zh: {
    title: '工作区管理',
    subtitle: '这里管理门户可见工作区、默认 alias，以及服务端根目录信息。',
    backHome: '门户首页',
    openApp: '进入工作台',
    admin: '管理',
    loading: '正在读取工作区…',
    loadFailed: '读取工作区失败。',
    saveFailed: '更新工作区失败。',
    saveDone: '工作区已更新。',
    currentDefault: '默认',
    visible: '已发布',
    hidden: '已隐藏',
    setDefault: '设为默认',
    hideFromPortal: '从门户隐藏',
    showInPortal: '发布到门户',
    alias: 'Alias',
    backend: '后端根目录',
    frontend: '前端根目录',
    configPath: '配置文件',
    visibleCount: '可见工作区',
    hiddenCount: '隐藏工作区',
    none: '当前没有已注册工作区。',
    missingFront: '未配置前端根目录',
  },
  en: {
    title: 'Workspaces',
    subtitle: 'Manage portal visibility, default alias selection, and server-side roots.',
    backHome: 'Portal',
    openApp: 'Open app',
    admin: 'Admin',
    loading: 'Loading workspaces…',
    loadFailed: 'Failed to load workspaces.',
    saveFailed: 'Failed to update workspace.',
    saveDone: 'Workspace updated.',
    currentDefault: 'Default',
    visible: 'Visible',
    hidden: 'Hidden',
    setDefault: 'Set default',
    hideFromPortal: 'Hide from portal',
    showInPortal: 'Publish to portal',
    alias: 'Alias',
    backend: 'Backend root',
    frontend: 'Frontend root',
    configPath: 'Config file',
    visibleCount: 'Visible',
    hiddenCount: 'Hidden',
    none: 'No workspaces registered yet.',
    missingFront: 'Frontend root not configured',
  },
} as const

export function WorkspacesPage() {
  const [language, setLanguage] = useState<UiLanguage>(detectBrowserLanguage())
  const [manualLanguage, setManualLanguage] = useState<UiLanguage | null>(null)
  const [workspaces, setWorkspaces] = useState<WorkspaceProfile[]>([])
  const [setup, setSetup] = useState<PortalWorkspaceSetup | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const [savingAlias, setSavingAlias] = useState<string | null>(null)
  const text = copy[language]

  async function load() {
    const [summary, workspacePayload, setupPayload] = await Promise.all([
      portalApi.getSummary(),
      portalApi.getWorkspaces(),
      portalApi.getSetup(),
    ])
    if (!manualLanguage) {
      setLanguage(summary.ui_language)
    }
    setWorkspaces(workspacePayload)
    setSetup(setupPayload)
  }

  useEffect(() => {
    let cancelled = false

    const run = async () => {
      try {
        await load()
        if (!cancelled) {
          setError(null)
        }
      } catch (cause) {
        if (!cancelled) {
          setError(cause instanceof Error ? cause.message : text.loadFailed)
        }
      }
    }

    void run()
    return () => {
      cancelled = true
    }
  }, [manualLanguage, text.loadFailed])

  useEffect(() => {
    document.documentElement.lang = language === 'zh' ? 'zh-CN' : 'en'
  }, [language])

  async function updateWorkspace(alias: string, payload: { portal_visible?: boolean; set_default?: boolean }) {
    setSavingAlias(alias)
    setError(null)
    setSuccess(null)
    try {
      await portalApi.updateWorkspace(alias, payload)
      await load()
      setSuccess(text.saveDone)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : text.saveFailed)
    } finally {
      setSavingAlias(null)
    }
  }

  return (
    <div className="min-h-screen bg-[#f7f5f1] text-[#0f172a]">
      <header className="mx-auto flex w-full max-w-[1320px] flex-col gap-4 border-b border-[#e7e1d8] px-5 py-4 sm:px-8 lg:flex-row lg:items-center lg:justify-between lg:px-10">
        <div className="flex flex-wrap items-center gap-3">
          <Link to="/" className="text-xs font-semibold uppercase tracking-[0.16em] text-[#64748b]">
            {text.backHome}
          </Link>
          <Link to="/admin" className="text-xs font-semibold uppercase tracking-[0.16em] text-[#64748b]">
            {text.admin}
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
          <h2 className="font-['Newsreader'] text-[2.6rem] leading-none tracking-[-0.05em] text-[#0f172a]">
            {text.title}
          </h2>
          <p className="mt-3 max-w-3xl text-sm leading-7 text-[#475569]">{text.subtitle}</p>
          {error ? <p className="mt-4 rounded-xl border border-[#fecaca] bg-[#fff5f5] px-4 py-3 text-sm text-[#991b1b]">{error}</p> : null}
          {success ? <p className="mt-4 rounded-xl border border-[#bbf7d0] bg-[#f0fdf4] px-4 py-3 text-sm text-[#166534]">{success}</p> : null}
          {!error && workspaces.length === 0 ? <p className="mt-4 text-sm text-[#64748b]">{text.loading}</p> : null}
        </section>

        <section className="grid gap-4 lg:grid-cols-3">
          <article className="rounded-[1.5rem] border border-[#e7e1d8] bg-white p-5">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#64748b]">{text.visibleCount}</p>
            <p className="mt-3 text-2xl font-semibold text-[#0f172a]">{setup?.visible_workspace_count ?? 0}</p>
          </article>
          <article className="rounded-[1.5rem] border border-[#e7e1d8] bg-white p-5">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#64748b]">{text.hiddenCount}</p>
            <p className="mt-3 text-2xl font-semibold text-[#0f172a]">{setup?.hidden_workspace_count ?? 0}</p>
          </article>
          <article className="rounded-[1.5rem] border border-[#e7e1d8] bg-white p-5">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#64748b]">{text.configPath}</p>
            <p className="mt-3 break-all text-sm leading-7 text-[#475569]">{setup?.alias_config_path ?? '-'}</p>
          </article>
        </section>

        <section className="grid gap-4">
          {workspaces.length === 0 ? <article className="rounded-[1.5rem] border border-[#e7e1d8] bg-white p-5 text-sm text-[#64748b]">{text.none}</article> : null}

          {workspaces.map((workspace) => (
            <article key={workspace.alias} className="rounded-[1.5rem] border border-[#e7e1d8] bg-white p-5">
              <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#64748b]">
                      {text.alias} · {workspace.alias}
                    </p>
                    {workspace.is_default ? (
                      <span className="inline-flex items-center gap-1 rounded-full border border-[#3556f5]/20 bg-[#eef2ff] px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.16em] text-[#3556f5]">
                        <Star className="h-3.5 w-3.5" />
                        {text.currentDefault}
                      </span>
                    ) : null}
                    <span className={`inline-flex items-center gap-1 rounded-full border px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.16em] ${workspace.portal_visible ? 'border-[#0f766e]/20 bg-[#ecfdf5] text-[#0f766e]' : 'border-[#d97706]/20 bg-[#fff7ed] text-[#b45309]'}`}>
                      {workspace.portal_visible ? <Eye className="h-3.5 w-3.5" /> : <EyeOff className="h-3.5 w-3.5" />}
                      {workspace.portal_visible ? text.visible : text.hidden}
                    </span>
                  </div>
                  <h3 className="mt-3 text-xl font-semibold text-[#0f172a]">{workspace.label}</h3>
                </div>

                <div className="flex flex-wrap gap-2">
                  {!workspace.is_default ? (
                    <button
                      type="button"
                      disabled={savingAlias === workspace.alias}
                      onClick={() => void updateWorkspace(workspace.alias, { set_default: true })}
                      className="rounded-xl border border-[#d8d0c3] bg-white px-4 py-2 text-sm font-semibold text-[#0f172a] disabled:opacity-50"
                    >
                      {text.setDefault}
                    </button>
                  ) : null}
                  <button
                    type="button"
                    disabled={savingAlias === workspace.alias}
                    onClick={() => void updateWorkspace(workspace.alias, { portal_visible: !workspace.portal_visible })}
                    className="rounded-xl border border-[#d8d0c3] bg-[#faf7f1] px-4 py-2 text-sm font-semibold text-[#0f172a] disabled:opacity-50"
                  >
                    {workspace.portal_visible ? text.hideFromPortal : text.showInPortal}
                  </button>
                  <Link
                    to="/app"
                    className="inline-flex items-center gap-2 rounded-xl bg-[#3556f5] px-4 py-2 text-sm font-semibold text-white"
                  >
                    {text.openApp}
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </div>
              </div>

              <div className="mt-5 grid gap-3 lg:grid-cols-2">
                <article className="rounded-xl border border-[#e7e1d8] bg-[#faf7f1] px-4 py-4">
                  <div className="flex items-center gap-2 text-[#3556f5]">
                    <FolderTree className="h-4 w-4" />
                    <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[#64748b]">{text.backend}</p>
                  </div>
                  <p className="mt-3 break-all text-sm leading-7 text-[#475569]">{workspace.back_root ?? '-'}</p>
                </article>

                <article className="rounded-xl border border-[#e7e1d8] bg-[#faf7f1] px-4 py-4">
                  <div className="flex items-center gap-2 text-[#3556f5]">
                    <FolderTree className="h-4 w-4" />
                    <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[#64748b]">{text.frontend}</p>
                  </div>
                  <p className="mt-3 break-all text-sm leading-7 text-[#475569]">{workspace.front_root ?? text.missingFront}</p>
                </article>
              </div>
            </article>
          ))}
        </section>
      </main>
    </div>
  )
}
