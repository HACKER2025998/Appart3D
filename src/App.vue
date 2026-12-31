<!-- Cadre commun : en-tête, page, pied de page, assistant et messages éphémères. -->
<script setup>
import { useRoute } from 'vue-router'
import AppHeader from './components/AppHeader.vue'
import AppFooter from './components/AppFooter.vue'
import Assistant from './components/Assistant.vue'
import Icon from './components/Icon.vue'
import { store } from './lib/store.js'
const route = useRoute()
</script>
<template>
  <AppHeader v-if="!route.meta.bare" />
  <RouterView v-slot="{ Component }"><Transition name="page" mode="out-in"><component :is="Component" :key="route.path.split('/')[1]" /></Transition></RouterView>
  <AppFooter v-if="!route.meta.solo && !route.meta.wide" />
  <Assistant v-if="!route.meta.solo && !route.meta.admin" />
  <TransitionGroup name="fade" tag="div" class="toasts" role="status"><p v-for="n in store.toasts" :key="n.id" :class="n.kind"><Icon :name="n.kind === 'bad' ? 'close' : 'check'" size="18" />{{ n.text }}</p></TransitionGroup>
</template>
<style>
.page-enter-active { transition: opacity .3s } .page-leave-active { transition: opacity .12s } .page-enter-from, .page-leave-to { opacity: 0 }
.toasts { position: fixed; z-index: 90; bottom: max(24px, env(safe-area-inset-bottom)); left: 50%; translate: -50% 0; display: grid; gap: 8px; justify-items: center; width: max-content; max-width: calc(100vw - 32px); pointer-events: none }
.toasts p { background: var(--ink); color: #fff; padding: 12px 20px 12px 15px; border-radius: 99px; display: flex; gap: 10px; align-items: center; font-size: 15px; box-shadow: var(--shadow) } .toasts .bad { background: #a5352b; border-radius: 18px }
</style>
