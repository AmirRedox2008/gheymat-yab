<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { fetchHistory, fetchOverview, refreshMarket } from './api'
import { directionFa, faNum, formatPrice, formatTime, unitFa } from './format'
import AlertsPanel from './components/AlertsPanel.vue'
import AssetCard from './components/AssetCard.vue'
import PriceChart from './components/PriceChart.vue'
import RsiChart from './components/RsiChart.vue'

const overview = ref(null)
const history = ref(null)
const selectedSymbol = ref('BTC')
const days = ref(30)
const loadingHistory = ref(false)
const refreshing = ref(false)
const error = ref('')

let timer = null

const mode = computed(() => overview.value?.mode ?? 'live')
const modeLabel = computed(() => (mode.value === 'live' ? 'زنده' : 'آزمایشی'))
const selectedAsset = computed(
  () => overview.value?.assets.find(a => a.symbol === selectedSymbol.value) ?? null
)
const fired = computed(() => overview.value?.fired_alerts ?? [])

function describeFired(item) {
  const asset = overview.value?.assets.find(a => a.symbol === item.asset_symbol)
  const decimals = asset?.decimals ?? 0
  const unit = asset ? unitFa(asset.unit) : ''
  return `هشدار «${item.asset_name} ${directionFa(item.direction)} ${formatPrice(item.threshold, decimals)} ${unit}» فعال شد — قیمت لحظه‌ای ${formatPrice(item.price, decimals)} ${unit}`
}

async function loadOverview() {
  try {
    overview.value = await fetchOverview()
    error.value = ''
  } catch {
    error.value = 'دریافت اطلاعات بازار ناموفق بود؛ مطمئن شو بک‌اند روی پورت ۸۰۰۰ در حال اجراست.'
  }
}

async function loadHistory() {
  loadingHistory.value = true
  try {
    history.value = await fetchHistory(selectedSymbol.value, days.value)
  } catch {
    history.value = null
  } finally {
    loadingHistory.value = false
  }
}

async function manualRefresh() {
  refreshing.value = true
  try {
    await refreshMarket()
    await Promise.all([loadOverview(), loadHistory()])
  } finally {
    refreshing.value = false
  }
}

function selectAsset(symbol) {
  if (selectedSymbol.value !== symbol) {
    selectedSymbol.value = symbol
  }
}

watch([selectedSymbol, days], loadHistory)

onMounted(() => {
  loadOverview()
  loadHistory()
  timer = setInterval(loadOverview, 60000)
})

onBeforeUnmount(() => clearInterval(timer))
</script>

<template>
  <div class="wrap">
    <header class="top">
      <div class="brand">
        <h1>قیمت‌یاب</h1>
        <span class="mode" :class="mode">{{ modeLabel }}</span>
      </div>
      <div class="meta">
        <span v-if="overview">آخرین به‌روزرسانی {{ formatTime(overview.fetched_at) }}</span>
        <button class="btn" :disabled="refreshing" @click="manualRefresh">
          {{ refreshing ? 'در حال رفرش…' : 'به‌روزرسانی' }}
        </button>
      </div>
    </header>

    <div v-if="error" class="banner error">{{ error }}</div>

    <div v-if="fired.length" class="banner fired">
      <div v-for="item in fired" :key="`${item.id}-${item.triggered_at}`">
        {{ describeFired(item) }}
      </div>
    </div>

    <section v-if="overview" class="cards">
      <AssetCard
        v-for="asset in overview.assets"
        :key="asset.symbol"
        :asset="asset"
        :selected="asset.symbol === selectedSymbol"
        @select="selectAsset(asset.symbol)"
      />
    </section>
    <div v-else class="placeholder">در حال دریافت اطلاعات بازار…</div>

    <section v-if="selectedAsset" class="chart-section">
      <div class="chart-head">
        <h2>{{ selectedAsset.name_fa }} <span class="sym">{{ selectedAsset.symbol }}</span></h2>
        <div class="range">
          <button
            v-for="d in [7, 30, 90]"
            :key="d"
            :class="{ active: days === d }"
            @click="days = d"
          >
            {{ faNum(d) }} روز
          </button>
        </div>
      </div>
      <PriceChart :history="history" :loading="loadingHistory" />
      <RsiChart :history="history" />
    </section>

    <AlertsPanel :assets="overview?.assets ?? []" />

    <footer class="foot">قیمت‌ها صرفاً جهت اطلاع است و توصیه سرمایه‌گذاری نیست.</footer>
  </div>
</template>
