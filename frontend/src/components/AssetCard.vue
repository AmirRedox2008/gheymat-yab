<script setup>
import { formatPercent, formatPrice, unitFa } from '../format'
import Sparkline from './Sparkline.vue'

defineProps({
  asset: { type: Object, required: true },
  selected: { type: Boolean, default: false }
})

defineEmits(['select'])
</script>

<template>
  <div
    class="card"
    :class="{ selected }"
    :style="{ '--c': asset.color }"
    @click="$emit('select', asset.symbol)"
  >
    <div class="card-head">
      <span class="dot"></span>
      <span class="name">{{ asset.name_fa }}</span>
      <span class="sym">{{ asset.symbol }}</span>
    </div>
    <div class="price">
      {{ formatPrice(asset.price, asset.decimals) }}
      <small>{{ unitFa(asset.unit) }}</small>
    </div>
    <div class="row">
      <span class="chg" :class="(asset.change24h ?? 0) >= 0 ? 'up' : 'down'">
        {{ formatPercent(asset.change24h) }}
      </span>
      <span class="rsi-tag">RSI {{ asset.rsi != null ? formatPrice(asset.rsi, 0) : '—' }}</span>
    </div>
    <Sparkline :points="asset.spark" :color="asset.color" />
  </div>
</template>
