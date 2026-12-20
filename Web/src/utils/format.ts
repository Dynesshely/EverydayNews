export function formatNumber(n: number): string {
  if (n >= 1_0000_0000) return (n / 1_0000_0000).toFixed(1) + '亿'
  if (n >= 1_0000) return (n / 1_0000).toFixed(1) + '万'
  return n.toLocaleString()
}

export function formatDate(dateKey: string): string {
  if (dateKey.length !== 8) return dateKey
  const y = dateKey.slice(0, 4)
  const m = dateKey.slice(4, 6)
  const d = dateKey.slice(6, 8)
  return `${y}-${m}-${d}`
}

import { sourceLabel } from './sources'

export function platformLabel(platform: string): string {
  return sourceLabel(platform)
}