<script setup>
import { computed, ref } from 'vue'
import HomeCard from '../components/HomeCard.vue'
import Icon from '../components/Icon.vue'
import { api } from '../lib/api.js'
import { store, toast } from '../lib/store.js'
import { err } from '../lib/i18n.js'
const homes = ref(null), saved = computed(() => (homes.value || []).filter(h => store.favorites.has(h.id)))
api('/homes').then(h => { homes.value = h }).catch(e => { homes.value = []; toast(err(e), 'bad') })
</script>
<template>
  <main class="wrap"><h1>{{ $t('nav_saved') }}</h1><div v-if="!homes" class="skeleton" style="height: 300px" /><div v-else-if="saved.length" class="grid"><HomeCard v-for="h in saved" :key="h.id" :home="h" /></div><div v-else class="empty"><Icon name="heart" size="38" /><h3>{{ $t('saved_empty') }}</h3><RouterLink class="btn dark" to="/homes">{{ $t('nav_homes') }}</RouterLink></div></main>
</template>
<style scoped>main { padding-top: 42px; min-height: 60vh } h1 { font-size: clamp(32px, 4vw, 46px); margin-bottom: 30px } .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 320px), 1fr)); gap: 36px 26px }</style>
