<script setup>
defineProps({
  points: { type: Array, default: () => [] },
  color: { type: String, default: '#10b981' }
})

function buildPath(points, width, height, pad) {
  if (!points || points.length < 2) return ''
  const xs = points.map(p => p.t)
  const ys = points.map(p => p.p)
  const minX = Math.min(...xs)
  const maxX = Math.max(...xs)
  const minY = Math.min(...ys)
  const maxY = Math.max(...ys)
  const rangeX = maxX - minX || 1
  const rangeY = maxY - minY || 1
  return points
    .map((p, i) => {
      const x = pad + ((p.t - minX) / rangeX) * (width - pad * 2)
      const y = height - pad - ((p.p - minY) / rangeY) * (height - pad * 2)
      return `${i === 0 ? 'M' : 'L'}${x.toFixed(2)},${y.toFixed(2)}`
    })
    .join(' ')
}
</script>

<template>
  <svg class="spark" viewBox="0 0 120 36" preserveAspectRatio="none">
    <path
      :d="buildPath(points, 120, 36, 2)"
      fill="none"
      :stroke="color"
      stroke-width="1.6"
      stroke-linejoin="round"
      stroke-linecap="round"
    />
  </svg>
</template>
