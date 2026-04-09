import { motion, useReducedMotion } from 'framer-motion'
import { ArrowRight } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { HeroCanvas } from '../components/HeroCanvas'
import { LanguageToggle } from '../components/LanguageToggle'
import { portalApi } from '../lib/api'
import { detectBrowserLanguage, portalCopy } from '../lib/i18n'
import type { PortalSummary, UiLanguage } from '../lib/types'

function formatDoctorStatus(
  status: string | undefined,
  copy: {
    runtimeDoctorOk: string
    runtimeDoctorWarn: string
    runtimeDoctorFail: string
    runtimeDoctorFallback: string
  },
) {
  if (status === 'pass') {
    return copy.runtimeDoctorOk
  }
  if (status === 'warn') {
    return copy.runtimeDoctorWarn
  }
  if (status === 'fail') {
    return copy.runtimeDoctorFail
  }
  return copy.runtimeDoctorFallback
}

export function LandingPage() {
  const prefersReducedMotion = useReducedMotion()
  const [summary, setSummary] = useState<PortalSummary | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [language, setLanguage] = useState<UiLanguage>(detectBrowserLanguage())
  const [manualLanguage, setManualLanguage] = useState<UiLanguage | null>(null)

  useEffect(() => {
    let cancelled = false

    const load = async () => {
      try {
        const payload = await portalApi.getSummary()
        if (!cancelled) {
          setSummary(payload)
          if (!manualLanguage) {
            setLanguage(payload.ui_language)
          }
          setError(null)
        }
      } catch (cause) {
        if (!cancelled) {
          setError(cause instanceof Error ? cause.message : 'Failed to load live summary.')
        }
      }
    }

    void load()
    const timer = window.setInterval(() => {
      void load()
    }, 8000)

    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [manualLanguage])

  useEffect(() => {
    document.documentElement.lang = language === 'zh' ? 'zh-CN' : 'en'
  }, [language])

  const copy = portalCopy[language]
  const primaryAccess = summary?.access_urls[0] ?? copy.landing.runtimeAccessFallback
  const visibleWorkspaces =
    summary?.workspaces.length
      ? summary.workspaces.slice(0, 3).map((item) => item.label)
      : [copy.landing.runtimeWorkspaceFallback]
  const heroWorkspace = summary?.workspaces[0]?.label ?? copy.landing.heroWorkspaceFallback
  const doctorStatusLabel = formatDoctorStatus(summary?.doctor_status, copy.landing)

  return (
    <div className="min-h-screen bg-[#f4efe7] text-[#0f172a]">
      <div className="fixed inset-0 -z-10 overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_left,rgba(53,86,245,0.08),transparent_30%),radial-gradient(circle_at_88%_10%,rgba(217,119,6,0.08),transparent_22%),linear-gradient(180deg,#faf7f1_0%,#f3eee6_46%,#ebe4d7_100%)]" />
        <div className="absolute left-[-10rem] top-10 h-[28rem] w-[28rem] rounded-full bg-[#3556f5]/8 blur-3xl" />
        <div className="absolute right-[-8rem] top-[-4rem] h-[24rem] w-[24rem] rounded-full bg-[#d97706]/8 blur-3xl" />
      </div>

      <a
        href="#portal-main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-5 focus:top-4 focus:z-50 focus:rounded-full focus:bg-[#0f172a] focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-white"
      >
        {copy.common.skipToMain}
      </a>

      <header className="mx-auto flex w-full max-w-7xl flex-wrap items-center justify-between gap-4 px-5 py-6 sm:px-8 lg:px-10">
        <Link to="/" className="inline-flex items-center gap-3">
          <span className="grid h-11 w-11 place-items-center rounded-2xl bg-[#0f172a] text-sm font-semibold uppercase tracking-[0.24em] text-[#f8f5ef]">
            DA
          </span>
          <span>
            <span className="block text-[11px] uppercase tracking-[0.32em] text-[#64748b]">
              {copy.landing.productName}
            </span>
            <span className="block font-['Newsreader'] text-[1.9rem] leading-none tracking-[-0.05em] text-[#0f172a]">
              {copy.landing.productPortal}
            </span>
          </span>
        </Link>

        <div className="flex flex-wrap items-center justify-end gap-3">
          <nav className="hidden items-center gap-6 text-sm text-[#475569] md:flex">
            <a href="#product" className="transition-colors duration-200 hover:text-[#0f172a]">
              {copy.landing.navProduct}
            </a>
            <a href="#runtime" className="transition-colors duration-200 hover:text-[#0f172a]">
              {copy.landing.navRuntime}
            </a>
            <a href="#surfaces" className="transition-colors duration-200 hover:text-[#0f172a]">
              {copy.landing.navSurfaces}
            </a>
            <Link to="/workspaces" className="transition-colors duration-200 hover:text-[#0f172a]">
              {language === 'zh' ? '工作区' : 'Workspaces'}
            </Link>
            <Link to="/admin" className="transition-colors duration-200 hover:text-[#0f172a]">
              {language === 'zh' ? '管理' : 'Admin'}
            </Link>
          </nav>

          <LanguageToggle
            language={language}
            labels={{ native: copy.common.languageNative, alt: copy.common.languageAlt }}
            onSelect={(nextLanguage) => {
              setManualLanguage(nextLanguage)
              setLanguage(nextLanguage)
            }}
          />

          <Link
            to="/app"
            className="inline-flex items-center gap-2 rounded-full bg-[#3556f5] px-4 py-2 text-sm font-semibold text-white shadow-[0_14px_28px_rgba(53,86,245,0.24)] transition-transform duration-200 ease-[cubic-bezier(0.22,1,0.36,1)] hover:-translate-y-0.5"
          >
            {copy.common.openApp}
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </header>

      <main
        id="portal-main"
        className="mx-auto flex w-full max-w-7xl flex-col gap-8 px-5 pb-16 sm:px-8 lg:gap-12 lg:px-10 lg:pb-20"
      >
        <section className="grid gap-8 pt-3 lg:grid-cols-[0.82fr_1.18fr] lg:items-start">
          <div className="max-w-3xl">
            <motion.div
              initial={prefersReducedMotion ? false : { opacity: 0, y: 10 }}
              animate={prefersReducedMotion ? undefined : { opacity: 1, y: 0 }}
              transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
              className="inline-flex items-center gap-2 rounded-full border border-[#0f172a]/8 bg-white/82 px-4 py-2 text-[11px] font-semibold uppercase tracking-[0.24em] text-[#475569] shadow-[0_10px_24px_rgba(15,23,42,0.04)]"
            >
              <span className="h-2 w-2 rounded-full bg-[#3556f5]" />
              {copy.landing.heroAnnouncement}
            </motion.div>

            <motion.p
              initial={prefersReducedMotion ? false : { opacity: 0, y: 10 }}
              animate={prefersReducedMotion ? undefined : { opacity: 1, y: 0 }}
              transition={{ duration: 0.45, delay: prefersReducedMotion ? 0 : 0.04, ease: [0.22, 1, 0.36, 1] }}
              className="mt-6 text-xs font-semibold uppercase tracking-[0.34em] text-[#64748b]"
            >
              {copy.landing.heroEyebrow}
            </motion.p>

            <motion.h1
              initial={prefersReducedMotion ? false : { opacity: 0, y: 16 }}
              animate={prefersReducedMotion ? undefined : { opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: prefersReducedMotion ? 0 : 0.08, ease: [0.22, 1, 0.36, 1] }}
              className="mt-5 text-balance font-['Newsreader'] text-[3.5rem] leading-[0.88] tracking-[-0.065em] text-[#0f172a] sm:text-[4.5rem] lg:text-[5.25rem]"
            >
              {copy.landing.heroTitleA}
              <span className="block text-[#3556f5]">{copy.landing.heroTitleB}</span>
            </motion.h1>

            <motion.p
              initial={prefersReducedMotion ? false : { opacity: 0, y: 18 }}
              animate={prefersReducedMotion ? undefined : { opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: prefersReducedMotion ? 0 : 0.12, ease: [0.22, 1, 0.36, 1] }}
              className="mt-6 max-w-xl text-base leading-8 text-[#475569] sm:text-lg"
            >
              {copy.landing.heroBody}
            </motion.p>

            <motion.div
              initial={prefersReducedMotion ? false : { opacity: 0, y: 18 }}
              animate={prefersReducedMotion ? undefined : { opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: prefersReducedMotion ? 0 : 0.16, ease: [0.22, 1, 0.36, 1] }}
              className="mt-7 flex flex-wrap gap-2"
            >
              {copy.landing.heroChips.map((item) => (
                <span
                  key={item}
                  className="inline-flex rounded-full border border-[#0f172a]/8 bg-white/78 px-3 py-1.5 text-[11px] font-semibold uppercase tracking-[0.22em] text-[#475569] shadow-[0_8px_18px_rgba(15,23,42,0.03)]"
                >
                  {item}
                </span>
              ))}
            </motion.div>

            <motion.div
              initial={prefersReducedMotion ? false : { opacity: 0, y: 18 }}
              animate={prefersReducedMotion ? undefined : { opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: prefersReducedMotion ? 0 : 0.22, ease: [0.22, 1, 0.36, 1] }}
              className="mt-8 flex flex-col gap-3 sm:flex-row"
            >
              <Link
                to="/app"
                className="inline-flex items-center justify-center gap-2 rounded-full bg-[#3556f5] px-6 py-3 text-sm font-semibold text-white shadow-[0_14px_28px_rgba(53,86,245,0.24)] transition-transform duration-200 ease-[cubic-bezier(0.22,1,0.36,1)] hover:-translate-y-0.5"
              >
                {copy.common.openApp}
                <ArrowRight className="h-4 w-4" />
              </Link>
              <a
                href="#surfaces"
                className="inline-flex items-center justify-center gap-2 rounded-full border border-[#0f172a]/10 bg-white/72 px-6 py-3 text-sm font-semibold text-[#0f172a]"
              >
                {copy.common.seeWorkflow}
              </a>
            </motion.div>
          </div>

          <motion.div
            initial={prefersReducedMotion ? false : { opacity: 0, x: 18 }}
            animate={prefersReducedMotion ? undefined : { opacity: 1, x: 0 }}
            transition={{ duration: 0.72, delay: prefersReducedMotion ? 0 : 0.12, ease: [0.22, 1, 0.36, 1] }}
          >
            <HeroCanvas
              queueDepth={summary?.queue_depth ?? 0}
              doctorStatus={doctorStatusLabel}
              accessUrlCount={summary?.access_urls.length ?? 0}
              eyebrow={copy.landing.heroCanvasEyebrow}
              panelTitle={copy.landing.heroCanvasTitle}
              panelBody={copy.landing.heroCanvasBody}
              workspaceLabel={copy.landing.heroRuntimeWorkspace}
              workspaceValue={heroWorkspace}
              accessLabel={copy.landing.heroRuntimeAccess}
              accessValue={primaryAccess}
              inputLabel={copy.landing.heroRuntimeInput}
              inputValue={copy.landing.heroRuntimeInputValue}
              deliveryLabel={copy.landing.heroRuntimeDelivery}
              deliveryValue={copy.landing.heroRuntimeDeliveryValue}
              doctorLabel={copy.landing.heroMetaDoctor}
              queueLabel={copy.landing.heroMetaQueue}
              urlsLabel={copy.landing.heroMetaUrls}
              stages={copy.landing.heroStages}
            />
          </motion.div>
        </section>

        <section
          id="product"
          className="grid gap-4 rounded-[2.25rem] border border-[#0f172a]/8 bg-white/68 p-6 shadow-[0_22px_64px_rgba(15,23,42,0.05)] sm:p-8 lg:grid-cols-[0.78fr_1.22fr]"
        >
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.34em] text-[#64748b]">
              {copy.landing.productEyebrow}
            </p>
            <h2 className="mt-4 font-['Newsreader'] text-4xl leading-[0.92] tracking-[-0.055em] text-[#0f172a] sm:text-5xl">
              {copy.landing.productTitle}
            </h2>
            <p className="mt-4 max-w-lg text-sm leading-7 text-[#475569] sm:text-base">
              {copy.landing.productBody}
            </p>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            {copy.landing.pillars.map((card, index) => (
              <motion.article
                key={card.title}
                initial={prefersReducedMotion ? false : { opacity: 0, y: 14 }}
                whileInView={prefersReducedMotion ? {} : { opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.22 }}
                transition={{ duration: 0.45, delay: prefersReducedMotion ? 0 : index * 0.05, ease: [0.22, 1, 0.36, 1] }}
                className="rounded-[1.7rem] border border-[#0f172a]/8 bg-[#faf7f1] p-5"
              >
                <p className="text-[11px] font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                  {(index + 1).toString().padStart(2, '0')}
                </p>
                <h3 className="mt-4 font-['Newsreader'] text-[1.75rem] leading-[0.96] tracking-[-0.045em] text-[#0f172a]">
                  {card.title}
                </h3>
                <p className="mt-3 text-sm leading-7 text-[#475569]">{card.body}</p>
              </motion.article>
            ))}
          </div>
        </section>

        <section id="runtime" className="grid gap-4 lg:grid-cols-[1.04fr_0.96fr]">
          <div className="rounded-[2.25rem] border border-[#0f172a]/8 bg-[#0f172a] px-6 py-7 text-white shadow-[0_30px_90px_rgba(15,23,42,0.18)] sm:px-8">
            <p className="text-xs font-semibold uppercase tracking-[0.34em] text-white/40">
              {copy.landing.runtimeEyebrow}
            </p>
            <h2 className="mt-4 font-['Newsreader'] text-4xl leading-[0.92] tracking-[-0.055em] text-white sm:text-5xl">
              {copy.landing.runtimeTitle}
            </h2>
            <p className="mt-4 max-w-xl text-sm leading-7 text-white/68 sm:text-base">
              {copy.landing.runtimeBody}
            </p>

            <div className="mt-6 grid gap-3 sm:grid-cols-2">
              <article className="sm:col-span-2 rounded-[1.7rem] border border-white/10 bg-white/6 p-4">
                <p className="text-[11px] font-semibold uppercase tracking-[0.24em] text-white/42">
                  {copy.landing.runtimePrimaryAccess}
                </p>
                <p className="mt-3 break-all font-mono text-[12px] leading-6 text-white/86 sm:text-[13px]">
                  {primaryAccess}
                </p>
                {(summary?.access_urls ?? []).length > 1 ? (
                  <div className="mt-4 flex flex-wrap gap-2">
                    {summary?.access_urls.slice(1, 3).map((url) => (
                      <span
                        key={url}
                        className="inline-flex rounded-full border border-white/10 bg-white/8 px-3 py-1 text-[11px] font-medium text-white/72"
                      >
                        {url}
                      </span>
                    ))}
                  </div>
                ) : null}
              </article>

              <article className="rounded-[1.7rem] border border-white/10 bg-white/6 p-4">
                <p className="text-[11px] font-semibold uppercase tracking-[0.24em] text-white/42">
                  {copy.landing.runtimeVisibleWorkspaces}
                </p>
                <p className="mt-3 text-sm leading-7 text-white/78">{visibleWorkspaces.join(' · ')}</p>
              </article>

              <article className="rounded-[1.7rem] border border-white/10 bg-white/6 p-4">
                <p className="text-[11px] font-semibold uppercase tracking-[0.24em] text-white/42">
                  {copy.landing.runtimeQueueState}
                </p>
                <div className="mt-3 flex flex-wrap gap-2">
                  <span className="inline-flex rounded-full border border-white/10 bg-white/8 px-3 py-1 text-[11px] font-medium text-white/78">
                    {copy.landing.runtimeDoctorStatus}: {doctorStatusLabel}
                  </span>
                  <span className="inline-flex rounded-full border border-white/10 bg-white/8 px-3 py-1 text-[11px] font-medium text-white/78">
                    {copy.landing.runtimeQueuedTasks}: {summary?.queue_depth ?? 0}
                  </span>
                </div>
              </article>
            </div>

            {error ? (
              <p className="mt-4 text-sm text-[#fdba74]" aria-live="polite">
                {copy.landing.runtimeUnavailable} {error}
              </p>
            ) : null}
          </div>

          <div className="grid gap-4">
            <section
              id="surfaces"
              className="rounded-[2.1rem] border border-[#0f172a]/8 bg-white/72 p-6 shadow-[0_18px_56px_rgba(15,23,42,0.05)]"
            >
              <p className="text-xs font-semibold uppercase tracking-[0.34em] text-[#64748b]">
                {copy.landing.surfacesEyebrow}
              </p>
              <h2 className="mt-4 font-['Newsreader'] text-4xl leading-[0.92] tracking-[-0.055em] text-[#0f172a]">
                {copy.landing.surfacesTitle}
              </h2>
              <p className="mt-4 text-sm leading-7 text-[#475569]">{copy.landing.surfacesBody}</p>

              <div className="mt-5 grid gap-3 sm:grid-cols-2">
                {copy.landing.surfaces.map((surface) => (
                  <article
                    key={surface.title}
                    className="rounded-[1.55rem] border border-[#0f172a]/8 bg-[#faf7f1] p-5"
                  >
                    <p className="text-[11px] font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                      {surface.route}
                    </p>
                    <h3 className="mt-3 font-['Newsreader'] text-[1.75rem] leading-[0.96] tracking-[-0.045em] text-[#0f172a]">
                      {surface.title}
                    </h3>
                    <p className="mt-3 text-sm leading-7 text-[#475569]">{surface.body}</p>
                    <div className="mt-4 flex flex-col gap-2">
                      {surface.points.map((point) => (
                        <div key={point} className="flex items-start gap-2 text-sm leading-6 text-[#475569]">
                          <span className="mt-2 h-1.5 w-1.5 rounded-full bg-[#3556f5]" />
                          <span>{point}</span>
                        </div>
                      ))}
                    </div>
                  </article>
                ))}
              </div>
            </section>

            <section className="rounded-[2.1rem] border border-[#0f172a]/8 bg-[#f7f2ea] p-6 shadow-[0_18px_56px_rgba(15,23,42,0.05)]">
              <p className="text-xs font-semibold uppercase tracking-[0.34em] text-[#64748b]">
                {copy.landing.stackEyebrow}
              </p>
              <h2 className="mt-4 font-['Newsreader'] text-4xl leading-[0.92] tracking-[-0.055em] text-[#0f172a]">
                {copy.landing.stackTitle}
              </h2>
              <p className="mt-4 text-sm leading-7 text-[#475569]">{copy.landing.stackBody}</p>

              <div className="mt-5 grid gap-3 sm:grid-cols-3">
                {copy.landing.stackLayers.map((layer) => (
                  <article
                    key={layer.title}
                    className="rounded-[1.45rem] border border-[#0f172a]/8 bg-white/86 p-4"
                  >
                    <p className="text-[11px] font-semibold uppercase tracking-[0.24em] text-[#64748b]">
                      {layer.title}
                    </p>
                    <p className="mt-3 text-sm leading-7 text-[#475569]">{layer.body}</p>
                  </article>
                ))}
              </div>
            </section>
          </div>
        </section>

        <section className="rounded-[2.3rem] border border-[#0f172a]/8 bg-[#0f172a] px-6 py-8 text-white sm:px-10 sm:py-10">
          <div className="grid gap-5 lg:grid-cols-[0.88fr_1.12fr] lg:items-end">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.34em] text-white/42">
                {copy.landing.launchEyebrow}
              </p>
              <h2 className="mt-4 max-w-3xl font-['Newsreader'] text-4xl leading-[0.92] tracking-[-0.055em] text-white sm:text-5xl">
                {copy.landing.launchTitle}
              </h2>
              <p className="mt-4 max-w-xl text-sm leading-7 text-white/68 sm:text-base">
                {copy.landing.launchBody}
              </p>
            </div>

            <div className="grid gap-3 sm:grid-cols-[minmax(0,1fr)_auto]">
              <div className="rounded-[1.8rem] border border-white/10 bg-white/7 px-5 py-4">
                <p className="text-[11px] font-semibold uppercase tracking-[0.24em] text-white/42">
                  {copy.landing.launchPrimaryAccess}
                </p>
                <p className="mt-3 break-all font-mono text-[12px] leading-6 text-white/84 sm:text-[13px]">
                  {primaryAccess}
                </p>
                <p className="mt-3 text-sm text-white/60">
                  {copy.landing.launchWorkspaceLabel}: {visibleWorkspaces.join(' · ')}
                </p>
              </div>

              <Link
                to="/app"
                className="inline-flex items-center justify-center gap-2 rounded-full bg-[#3556f5] px-6 py-3 text-sm font-semibold text-white shadow-[0_14px_28px_rgba(53,86,245,0.24)] transition-transform duration-200 ease-[cubic-bezier(0.22,1,0.36,1)] hover:-translate-y-0.5 sm:self-end"
              >
                {copy.landing.ctaButton}
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </section>
      </main>
    </div>
  )
}
