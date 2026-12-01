<script setup>
import {
  CategoryScale,
  Chart,
  Filler,
  Legend,
  LineController,
  LineElement,
  LinearScale,
  PointElement,
  Tooltip
} from 'chart.js'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { formatDateLabel, formatPrice } from '../format'

Chart.register(
  LineController,
  LineElement,
  PointElement,
  LinearScale,
  CategoryScale,
  Filler,
  Tooltip,
  Legend
)
Chart.defaults.font.family = 'Vazirmatn, Tahoma, sans-serif'
Chart.defaults.font.size = 11
Chart.defaults.color = '#8f8f9d'

const props = defineProps({
  history: { type: Object, default: null },
  loading: { type: Boolean, default: false }
})

const canvas = ref(null)
let chart = null

function hexToRgba(hex, alpha) {
  const value = parseInt(hex.slice(1), 16)
  const r = (value >> 16) & 255
  const g = (value >> 8) & 255
  const b = value & 255
  return `rgba(${r}, ${g}, ${b}, ${alpha})`
}

function buildData(history) {
  return {
    labels: history.points.map(p => formatDateLabel(p.t)),
    datasets: [
      {
        label: 'قیمت',
        data: history.points.map(p => p.price),
        borderColor: history.color,
        backgroundColor: hexToRgba(history.color, 0.1),
        fill: true,
        borderWidth: 2,
        pointRadius: 0,
        tension: 0.25
      },
      {
        label: 'میانگین ۲۰ روزه',
        data: history.points.map(p => p.sma20),
        borderColor: '#f59e0b',
        borderWidth: 1.4,
        pointRadius: 0,
        spanGaps: true,
        tension: 0.25
      },
      {
        label: 'میانگین ۵۰ روزه',
        data: history.points.map(p => p.sma50),
        borderColor: '#6b7280',
        borderWidth: 1.4,
        borderDash: [6, 5],
        pointRadius: 0,
        spanGaps: true,
        tension: 0.25
      }
    ]
  }
}

function render() {
  if (!props.history || !canvas.value) return
  const data = buildData(props.history)
  if (chart) {
    chart.data.labels = data.labels
    chart.data.datasets = data.datasets
    chart.update()
    return
  }
  chart = new Chart(canvas.value, {
    type: 'line',
    data,
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { rtl: true, labels: { usePointStyle: true, boxWidth: 8 } },
        tooltip: {
          rtl: true,
          textDirection: 'rtl',
          callbacks: {
            label: ctx =>
              `${ctx.dataset.label}: ${formatPrice(ctx.parsed.y, props.history.decimals)}`
          }
        }
      },
      scales: {
        x: {
          grid: { color: '#232329' },
          ticks: { maxTicksLimit: 9, maxRotation: 0 }
        },
        y: {
          position: 'right',
          grid: { color: '#232329' },
          ticks: {
            callback: value => formatPrice(value, props.history.decimals)
          }
        }
      }
    }
  })
}

watch(() => props.history, render, { deep: false })
onMounted(render)
onBeforeUnmount(() => {
  if (chart) chart.destroy()
})
</script>

<template>
  <div class="chart-box" :class="{ loading }">
    <canvas ref="canvas"></canvas>
  </div>
</template>
