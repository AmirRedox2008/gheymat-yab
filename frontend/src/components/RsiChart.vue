<script setup>
import {
  CategoryScale,
  Chart,
  Legend,
  LineController,
  LineElement,
  LinearScale,
  PointElement,
  Tooltip
} from 'chart.js'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { formatDateLabel } from '../format'

Chart.register(
  LineController,
  LineElement,
  PointElement,
  LinearScale,
  CategoryScale,
  Tooltip,
  Legend
)
Chart.defaults.font.family = 'Vazirmatn, Tahoma, sans-serif'
Chart.defaults.font.size = 11
Chart.defaults.color = '#8f8f9d'

const props = defineProps({
  history: { type: Object, default: null }
})

const canvas = ref(null)
let chart = null

function render() {
  if (!props.history || !canvas.value) return
  const labels = props.history.points.map(p => formatDateLabel(p.t))
  const data = {
    labels,
    datasets: [
      {
        label: 'RSI ۱۴',
        data: props.history.points.map(p => p.rsi14),
        borderColor: '#10b981',
        borderWidth: 1.6,
        pointRadius: 0,
        spanGaps: true,
        tension: 0.25
      },
      {
        label: 'اشباع خرید ۷۰',
        data: labels.map(() => 70),
        borderColor: '#f43f5e',
        borderDash: [4, 4],
        borderWidth: 1,
        pointRadius: 0
      },
      {
        label: 'اشباع فروش ۳۰',
        data: labels.map(() => 30),
        borderColor: '#22c55e',
        borderDash: [4, 4],
        borderWidth: 1,
        pointRadius: 0
      }
    ]
  }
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
        tooltip: { rtl: true, textDirection: 'rtl' }
      },
      scales: {
        x: {
          grid: { color: '#232329' },
          ticks: { maxTicksLimit: 9, maxRotation: 0 }
        },
        y: {
          position: 'right',
          min: 0,
          max: 100,
          grid: { color: '#232329' }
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
  <div class="chart-box small">
    <canvas ref="canvas"></canvas>
  </div>
</template>
