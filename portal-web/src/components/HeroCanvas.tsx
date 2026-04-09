import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import type { CSSProperties, PointerEvent as ReactPointerEvent } from 'react'
import { useState } from 'react'

type HeroStage = {
  title: string
  body: string
  note: string
  accent: string
}

type HeroCanvasProps = {
  queueDepth: number
  doctorStatus: string
  accessUrlCount: number
  eyebrow: string
  panelTitle: string
  panelBody: string
  workspaceLabel: string
  workspaceValue: string
  accessLabel: string
  accessValue: string
  inputLabel: string
  inputValue: string
  deliveryLabel: string
  deliveryValue: string
  doctorLabel: string
  queueLabel: string
  urlsLabel: string
  stages: readonly HeroStage[]
}

const orbitNodes = [
  { x: 132, y: 178, align: 'left' },
  { x: 340, y: 108, align: 'center' },
  { x: 768, y: 142, align: 'right' },
  { x: 804, y: 392, align: 'right' },
  { x: 208, y: 468, align: 'left' },
] as const

const orbitPath =
  'M132 178C182 128 244 108 340 108C478 108 620 118 768 142C824 202 830 290 804 392C704 452 560 486 418 490C332 492 262 486 208 468C160 420 134 314 132 178Z'

const defaultPointer = { x: 50, y: 22 }

type FocusCardProps = {
  activeIndex: number
  activeStage: HeroStage
  stages: readonly HeroStage[]
  workspaceLabel: string
  workspaceValue: string
  accessLabel: string
  accessValue: string
  inputLabel: string
  inputValue: string
  deliveryLabel: string
  deliveryValue: string
  prefersReducedMotion: boolean
}

function FocusCard({
  activeIndex,
  activeStage,
  stages,
  workspaceLabel,
  workspaceValue,
  accessLabel,
  accessValue,
  inputLabel,
  inputValue,
  deliveryLabel,
  deliveryValue,
  prefersReducedMotion,
}: FocusCardProps) {
  return (
    <div className="rounded-[2rem] border border-[#0f172a]/8 bg-[linear-gradient(180deg,rgba(255,255,255,0.98),rgba(247,242,235,0.96))] p-5 shadow-[0_24px_80px_rgba(15,23,42,0.12)] backdrop-blur-sm sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-[11px] font-semibold uppercase tracking-[0.28em] text-[#64748b]">
          {(activeIndex + 1).toString().padStart(2, '0')} / {stages.length.toString().padStart(2, '0')}
        </p>
        <span
          className="inline-flex rounded-full px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.22em]"
          style={{ backgroundColor: `${activeStage.accent}14`, color: activeStage.accent }}
        >
          {activeStage.title}
        </span>
      </div>

      <AnimatePresence mode="wait">
        <motion.div
          key={activeStage.title}
          initial={prefersReducedMotion ? false : { opacity: 0, y: 10 }}
          animate={prefersReducedMotion ? undefined : { opacity: 1, y: 0 }}
          exit={prefersReducedMotion ? undefined : { opacity: 0, y: -10 }}
          transition={{ duration: 0.26, ease: [0.22, 1, 0.36, 1] }}
          className="mt-5"
        >
          <h4 className="font-['Newsreader'] text-[2.1rem] leading-[0.92] tracking-[-0.055em] text-[#0f172a] sm:text-[2.45rem]">
            {activeStage.title}
          </h4>
          <p className="mt-4 max-w-[30rem] text-sm leading-7 text-[#475569] sm:text-[0.97rem]">
            {activeStage.body}
          </p>
          <p className="mt-4 inline-flex rounded-full border border-[#0f172a]/8 bg-white/78 px-3 py-1.5 text-[11px] font-medium text-[#475569]">
            {activeStage.note}
          </p>
        </motion.div>
      </AnimatePresence>

      <div className="mt-5 grid gap-3 sm:grid-cols-2">
        {[
          { label: workspaceLabel, value: workspaceValue },
          { label: accessLabel, value: accessValue, mono: true },
          { label: inputLabel, value: inputValue },
          { label: deliveryLabel, value: deliveryValue },
        ].map((item) => (
          <div
            key={item.label}
            className="rounded-[1.35rem] border border-[#0f172a]/8 bg-white/78 px-4 py-3"
          >
            <p className="text-[10px] font-semibold uppercase tracking-[0.22em] text-[#94a3b8]">
              {item.label}
            </p>
            <p
              className={`mt-2 text-sm font-medium text-[#0f172a] ${
                item.mono ? 'break-all font-mono text-[12px] sm:text-[13px]' : 'leading-6'
              }`}
            >
              {item.value}
            </p>
          </div>
        ))}
      </div>
    </div>
  )
}

type StageButtonProps = {
  stage: HeroStage
  index: number
  active: boolean
  prefersReducedMotion: boolean
  onSelect: (index: number) => void
  style?: CSSProperties
  className?: string
}

function StageButton({
  stage,
  index,
  active,
  prefersReducedMotion,
  onSelect,
  style,
  className,
}: StageButtonProps) {
  return (
    <motion.button
      type="button"
      onMouseEnter={() => onSelect(index)}
      onFocus={() => onSelect(index)}
      onClick={() => onSelect(index)}
      aria-pressed={active}
      initial={prefersReducedMotion ? false : { opacity: 0, y: 10 }}
      animate={
        prefersReducedMotion
          ? undefined
          : {
              opacity: 1,
              y: active ? -4 : 0,
              scale: active ? 1.02 : 1,
            }
      }
      transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1], delay: index * 0.05 }}
      className={className}
      style={style}
    >
      <div
        className="rounded-[1.45rem] border bg-white/92 px-4 py-3 text-left shadow-[0_16px_34px_rgba(15,23,42,0.08)] transition-[border-color,box-shadow,transform] duration-200 ease-[cubic-bezier(0.22,1,0.36,1)]"
        style={
          active
            ? {
                borderColor: `${stage.accent}55`,
                boxShadow: `0 18px 40px ${stage.accent}20`,
              }
            : undefined
        }
      >
        <div className="flex items-center justify-between gap-3">
          <span
            className="inline-flex h-7 min-w-7 items-center justify-center rounded-full px-2 text-[10px] font-semibold uppercase tracking-[0.18em]"
            style={{ backgroundColor: `${stage.accent}14`, color: stage.accent }}
          >
            {(index + 1).toString().padStart(2, '0')}
          </span>
          <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: stage.accent }} />
        </div>
        <p className="mt-3 text-sm font-semibold tracking-[-0.02em] text-[#0f172a]">{stage.title}</p>
      </div>
    </motion.button>
  )
}

type StatsStripProps = {
  doctorLabel: string
  doctorStatus: string
  queueLabel: string
  queueDepth: number
  urlsLabel: string
  accessUrlCount: number
}

function StatsStrip({
  doctorLabel,
  doctorStatus,
  queueLabel,
  queueDepth,
  urlsLabel,
  accessUrlCount,
}: StatsStripProps) {
  return (
    <div className="grid gap-3 sm:grid-cols-3">
      {[
        { label: doctorLabel, value: doctorStatus },
        { label: queueLabel, value: String(queueDepth) },
        { label: urlsLabel, value: String(accessUrlCount) },
      ].map((item) => (
        <div
          key={item.label}
          className="rounded-[1.25rem] border border-[#0f172a]/8 bg-white/82 px-4 py-3 backdrop-blur-sm"
        >
          <p className="text-[10px] font-semibold uppercase tracking-[0.22em] text-[#94a3b8]">
            {item.label}
          </p>
          <p className="mt-2 text-sm font-semibold text-[#0f172a]">{item.value}</p>
        </div>
      ))}
    </div>
  )
}

export function HeroCanvas({
  queueDepth,
  doctorStatus,
  accessUrlCount,
  eyebrow,
  panelTitle,
  panelBody,
  workspaceLabel,
  workspaceValue,
  accessLabel,
  accessValue,
  inputLabel,
  inputValue,
  deliveryLabel,
  deliveryValue,
  doctorLabel,
  queueLabel,
  urlsLabel,
  stages,
}: HeroCanvasProps) {
  const prefersReducedMotion = useReducedMotion() ?? false
  const [activeIndex, setActiveIndex] = useState(0)
  const [pointer, setPointer] = useState(defaultPointer)
  const activeStage = stages[activeIndex] ?? stages[0]

  const stageGlowStyle: CSSProperties = {
    backgroundImage: [
      `radial-gradient(circle at ${pointer.x}% ${pointer.y}%, rgba(53,86,245,0.08), transparent 18%)`,
      'radial-gradient(circle at 82% 14%, rgba(217,119,6,0.08), transparent 18%)',
      'linear-gradient(180deg,rgba(255,255,255,0.9),rgba(243,238,228,0.96))',
    ].join(','),
  }

  const handlePointerMove = (event: ReactPointerEvent<HTMLElement>) => {
    if (prefersReducedMotion) {
      return
    }

    const bounds = event.currentTarget.getBoundingClientRect()
    const x = ((event.clientX - bounds.left) / bounds.width) * 100
    const y = ((event.clientY - bounds.top) / bounds.height) * 100
    setPointer({ x, y })
  }

  return (
    <section
      className="relative isolate overflow-hidden rounded-[2.5rem] border border-[#0f172a]/8 px-5 py-5 shadow-[0_42px_120px_rgba(15,23,42,0.12)] sm:px-6 sm:py-6"
      onPointerMove={handlePointerMove}
      onPointerLeave={() => setPointer(defaultPointer)}
    >
      <div className="pointer-events-none absolute inset-0" style={stageGlowStyle} />
      <div className="pointer-events-none absolute inset-[18px] rounded-[2.15rem] border border-white/68" />
      <div className="pointer-events-none absolute inset-[22px] rounded-[2rem] bg-[linear-gradient(rgba(148,163,184,0.07)_1px,transparent_1px),linear-gradient(90deg,rgba(148,163,184,0.07)_1px,transparent_1px)] bg-[size:28px_28px] opacity-55" />

      <div className="relative">
        <div className="max-w-[34rem] px-1">
          <p className="text-[11px] font-semibold uppercase tracking-[0.28em] text-[#64748b]">{eyebrow}</p>
          <h3 className="mt-3 font-['Newsreader'] text-[2.1rem] leading-[0.92] tracking-[-0.055em] text-[#0f172a] sm:text-[2.55rem]">
            {panelTitle}
          </h3>
          <p className="mt-4 max-w-[30rem] text-sm leading-7 text-[#475569]">{panelBody}</p>
        </div>

        <div className="mt-6 md:hidden">
          <FocusCard
            activeIndex={activeIndex}
            activeStage={activeStage}
            stages={stages}
            workspaceLabel={workspaceLabel}
            workspaceValue={workspaceValue}
            accessLabel={accessLabel}
            accessValue={accessValue}
            inputLabel={inputLabel}
            inputValue={inputValue}
            deliveryLabel={deliveryLabel}
            deliveryValue={deliveryValue}
            prefersReducedMotion={prefersReducedMotion}
          />

          <div className="mt-4 grid grid-cols-2 gap-3">
            {stages.map((stage, index) => (
              <StageButton
                key={stage.title}
                stage={stage}
                index={index}
                active={index === activeIndex}
                prefersReducedMotion={prefersReducedMotion}
                onSelect={setActiveIndex}
              />
            ))}
          </div>

          <div className="mt-4">
            <StatsStrip
              doctorLabel={doctorLabel}
              doctorStatus={doctorStatus}
              queueLabel={queueLabel}
              queueDepth={queueDepth}
              urlsLabel={urlsLabel}
              accessUrlCount={accessUrlCount}
            />
          </div>
        </div>

        <div className="relative mt-6 hidden min-h-[34rem] md:block lg:min-h-[36rem]">
          <svg
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 h-full w-full"
            viewBox="0 0 920 620"
            fill="none"
            preserveAspectRatio="none"
          >
            <path d={orbitPath} stroke="rgba(100,116,139,0.16)" strokeWidth="2" strokeLinecap="round" />
            <path d={orbitPath} stroke="rgba(100,116,139,0.06)" strokeWidth="20" strokeLinecap="round" />
            {!prefersReducedMotion ? (
              <motion.circle
                r="7"
                fill={activeStage?.accent ?? '#3556f5'}
                initial={{ offsetDistance: '0%' }}
                animate={{ offsetDistance: '100%' }}
                transition={{ duration: 7, repeat: Number.POSITIVE_INFINITY, ease: 'linear' }}
                style={{ offsetPath: `path("${orbitPath}")` }}
              />
            ) : null}
          </svg>

          <div className="absolute inset-x-0 top-6 flex justify-center px-8">
            <div className="w-full max-w-[31rem]">
              <FocusCard
                activeIndex={activeIndex}
                activeStage={activeStage}
                stages={stages}
                workspaceLabel={workspaceLabel}
                workspaceValue={workspaceValue}
                accessLabel={accessLabel}
                accessValue={accessValue}
                inputLabel={inputLabel}
                inputValue={inputValue}
                deliveryLabel={deliveryLabel}
                deliveryValue={deliveryValue}
                prefersReducedMotion={prefersReducedMotion}
              />
            </div>
          </div>

          {stages.map((stage, index) => {
            const node = orbitNodes[index]
            const active = index === activeIndex
            const alignClass =
              node.align === 'right'
                ? 'items-end text-right'
                : node.align === 'center'
                  ? 'items-center text-center'
                  : 'items-start text-left'

            return (
              <StageButton
                key={stage.title}
                stage={stage}
                index={index}
                active={active}
                prefersReducedMotion={prefersReducedMotion}
                onSelect={setActiveIndex}
                className={`absolute z-10 flex w-[10.5rem] -translate-x-1/2 -translate-y-1/2 flex-col ${alignClass}`}
                style={{ left: `${(node.x / 920) * 100}%`, top: `${(node.y / 620) * 100}%` }}
              />
            )
          })}

          <div className="absolute inset-x-0 bottom-0 px-5 lg:px-8">
            <StatsStrip
              doctorLabel={doctorLabel}
              doctorStatus={doctorStatus}
              queueLabel={queueLabel}
              queueDepth={queueDepth}
              urlsLabel={urlsLabel}
              accessUrlCount={accessUrlCount}
            />
          </div>
        </div>
      </div>
    </section>
  )
}
