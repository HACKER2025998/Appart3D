<!-- Choix de la langue et de la devise. -->
<script setup>
import { LANGS, i18n, setLang } from '../lib/i18n.js'
import { api } from '../lib/api.js'
import { RATES } from '../lib/format.js'
import { setCurrency, store } from '../lib/store.js'
const pick = async l => { await setLang(l); if (store.user) api('/auth/me', { method: 'PATCH', body: { language: l } }).catch(() => {}) }
</script>
<template>
  <div class="lp">
    <select :value="i18n.lang" :aria-label="$t('language')" @change="pick($event.target.value)"><option v-for="[c, n] in LANGS" :key="c" :value="c">{{ n }}</option></select>
    <select :value="store.currency" :aria-label="$t('currency')" @change="setCurrency($event.target.value)"><option v-for="(_, c) in RATES" :key="c">{{ c }}</option></select>
  </div>
</template>
<style scoped>
.lp { display: flex; gap: 2px } select { appearance: none; border: 0; background: transparent; padding: 9px 10px; border-radius: 9px; cursor: pointer; font-size: 15px; font-weight: 500 } select:hover { background: rgb(18 48 58 / .07) } option { color: #12303a; background: #fff }
</style>
