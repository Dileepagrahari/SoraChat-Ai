import type { ReactNode } from 'react'

export type IconName =
  | 'sparkles'
  | 'plus'
  | 'panel'
  | 'message'
  | 'arrow-up'
  | 'code'
  | 'bug'
  | 'file'
  | 'menu'
  | 'close'
  | 'trash'

const iconContent: Record<IconName, ReactNode> = {
  sparkles: (
    <>
      <path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Z" />
      <path d="m19 14 .9 2.1L22 17l-2.1.9L19 20l-.9-2.1L16 17l2.1-.9L19 14Z" />
      <path d="m5 15 .7 1.3L7 17l-1.3.7L5 19l-.7-1.3L3 17l1.3-.7L5 15Z" />
    </>
  ),
  plus: <path d="M12 5v14M5 12h14" />,
  panel: (
    <>
      <rect x="3" y="4" width="18" height="16" rx="2" />
      <path d="M9 4v16" />
    </>
  ),
  message: (
    <>
      <path d="M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8v.5Z" />
    </>
  ),
  'arrow-up': <path d="M12 19V5m-7 7 7-7 7 7" />,
  code: (
    <>
      <path d="m8 17-5-5 5-5M16 7l5 5-5 5M14 4l-4 16" />
    </>
  ),
  bug: (
    <>
      <path d="M8 8h8v9a4 4 0 0 1-8 0V8Z" />
      <path d="M10 4.5a2 2 0 0 1 4 0M3 13h5m8 0h5M4.5 7.5 8 10m12.5-2.5L17 10M5 19l3-2m11 2-3-2" />
    </>
  ),
  file: (
    <>
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
      <path d="M14 2v6h6M8 13h8m-8 4h8" />
    </>
  ),
  menu: (
    <>
      <path d="M4 6h16M4 12h16M4 18h16" />
    </>
  ),
  close: <path d="m18 6-12 12M6 6l12 12" />,
  trash: (
    <>
      <path d="M3 6h18M8 6V4h8v2m2 0-.8 14H6L5 6" />
      <path d="M10 10v6m4-6v6" />
    </>
  ),
}

interface IconProps {
  name: IconName
  size?: number
  className?: string
}

export function Icon({ name, size = 18, className }: IconProps) {
  return (
    <svg
      aria-hidden="true"
      className={className}
      fill="none"
      height={size}
      stroke="currentColor"
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth="1.7"
      viewBox="0 0 24 24"
      width={size}
    >
      {iconContent[name]}
    </svg>
  )
}
