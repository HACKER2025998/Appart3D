<!-- Fenêtre modale native : focus piégé et touche Échap gérés par le navigateur. -->
<script setup>
import { onMounted, ref } from 'vue'
import Icon from './Icon.vue'
defineProps({ title: String, wide: Boolean })
const emit = defineEmits(['close']), box = ref()
onMounted(() => box.value.showModal())
</script>
<template>
  <dialog ref="box" :class="{ wide }" @cancel.prevent="emit('close')" @mousedown.self="emit('close')">
    <div class="in">
      <header class="row between"><h3>{{ title }}</h3><button class="round" :aria-label="$t('close')" @click="emit('close')"><Icon name="close" /></button></header>
      <slot />
    </div>
  </dialog>
</template>
<style scoped>
dialog { border: 0; padding: 0; border-radius: 22px; width: min(480px, calc(100vw - 24px)); max-height: calc(100dvh - 24px); color: inherit; box-shadow: var(--shadow); animation: up .35s var(--ease) }
.wide { width: min(860px, calc(100vw - 24px)) }
dialog::backdrop { background: rgb(18 48 58 / .45); backdrop-filter: blur(5px) }
.in { padding: 26px; display: grid; gap: 20px } header { flex-wrap: nowrap }
@keyframes up { from { opacity: 0; transform: translateY(24px) scale(.98) } }
@media (max-width: 640px) { .in { padding: 18px } }
</style>
