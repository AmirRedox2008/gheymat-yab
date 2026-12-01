export function formatPrice(value, decimals = 0) {
  if (value == null) return '—'
  return value.toLocaleString('fa-IR', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals
  })
}

export function formatPercent(value) {
  if (value == null) return '—'
  const sign = value >= 0 ? '+' : '−'
  return `${sign}${Math.abs(value).toLocaleString('fa-IR', { maximumFractionDigits: 2 })}٪`
}

export function formatTime(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleTimeString('fa-IR', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
}

export function formatDateLabel(ts) {
  return new Date(ts).toLocaleDateString('fa-IR', { month: 'short', day: 'numeric' })
}

export function faNum(value) {
  return Number(value).toLocaleString('fa-IR')
}

export function unitFa(unit) {
  return unit === 'USD' ? 'دلار' : 'تومان'
}

export function directionFa(direction) {
  return direction === 'above' ? 'بالاتر از' : 'پایین‌تر از'
}
