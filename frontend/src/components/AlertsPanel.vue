<script setup>
import { onMounted, ref } from 'vue'
import { createAlert, deleteAlert, fetchAlerts } from '../api'
import { directionFa, formatPrice, unitFa } from '../format'

const props = defineProps({
  assets: { type: Array, default: () => [] }
})

const alerts = ref([])
const symbol = ref('BTC')
const direction = ref('above')
const threshold = ref('')
const busy = ref(false)
const error = ref('')

async function load() {
  try {
    alerts.value = await fetchAlerts()
  } catch {
    alerts.value = []
  }
}

async function submit() {
  const value = Number(threshold.value)
  if (!symbol.value || !threshold.value || !(value > 0)) {
    error.value = 'قیمت هشدار را با عددی بزرگ‌تر از صفر وارد کن'
    return
  }
  busy.value = true
  error.value = ''
  try {
    await createAlert({ symbol: symbol.value, direction: direction.value, threshold: value })
    threshold.value = ''
    await load()
  } catch {
    error.value = 'ثبت هشدار ناموفق بود'
  } finally {
    busy.value = false
  }
}

async function remove(id) {
  try {
    await deleteAlert(id)
    await load()
  } catch {
    error.value = 'حذف هشدار ناموفق بود'
  }
}

onMounted(load)
</script>

<template>
  <section class="panel">
    <h2>هشدارهای قیمت</h2>

    <form class="alert-form" @submit.prevent="submit">
      <select v-model="symbol">
        <option v-for="asset in assets" :key="asset.symbol" :value="asset.symbol">
          {{ asset.name_fa }}
        </option>
      </select>
      <select v-model="direction">
        <option value="above">بالاتر از</option>
        <option value="below">پایین‌تر از</option>
      </select>
      <input v-model="threshold" type="number" min="0" step="any" placeholder="قیمت هشدار" />
      <button class="btn" type="submit" :disabled="busy">ثبت هشدار</button>
      <span v-if="error" class="form-error">{{ error }}</span>
    </form>

    <ul v-if="alerts.length" class="alert-list">
      <li v-for="alert in alerts" :key="alert.id" class="alert-item">
        <span class="dot" :style="{ background: alert.color }"></span>
        <span class="desc">
          {{ alert.asset_name }}
          {{ directionFa(alert.direction) }}
          {{ formatPrice(alert.threshold, alert.decimals) }}
          {{ unitFa(alert.unit) }}
        </span>
        <span class="status" :class="{ triggered: alert.triggered }">
          {{ alert.triggered ? 'فعال شده' : 'در انتظار' }}
        </span>
        <button class="del" title="حذف" @click="remove(alert.id)">×</button>
      </li>
    </ul>
    <p v-else class="empty">هنوز هشداری ثبت نشده؛ اولین شرطت را بساز.</p>
  </section>
</template>
