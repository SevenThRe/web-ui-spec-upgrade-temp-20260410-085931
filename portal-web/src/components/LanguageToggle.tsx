import type { UiLanguage } from '../lib/types'

type LanguageToggleProps = {
  language: UiLanguage
  labels: {
    native: string
    alt: string
  }
  onSelect: (language: UiLanguage) => void
}

export function LanguageToggle({ language, labels, onSelect }: LanguageToggleProps) {
  return (
    <div className="inline-flex rounded-full border border-[#0f172a]/10 bg-white/84 p-1 shadow-[0_8px_18px_rgba(15,23,42,0.03)]">
      <button
        type="button"
        onClick={() => onSelect('zh')}
        className={`rounded-full px-3 py-1 text-xs font-semibold ${
          language === 'zh' ? 'bg-[#0f172a] text-white' : 'text-[#475569]'
        }`}
      >
        {labels.native}
      </button>
      <button
        type="button"
        onClick={() => onSelect('en')}
        className={`rounded-full px-3 py-1 text-xs font-semibold ${
          language === 'en' ? 'bg-[#0f172a] text-white' : 'text-[#475569]'
        }`}
      >
        {labels.alt}
      </button>
    </div>
  )
}
