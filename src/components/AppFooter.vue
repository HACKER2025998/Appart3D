<script setup>
import Logo from './Logo.vue'
import LangPicker from './LangPicker.vue'
</script>
<template>
  <footer><div class="wrap">
    <div class="a"><Logo /><p class="soft">{{ $t('footer_line') }}</p><LangPicker /></div>
    <nav><b>{{ $t('footer_explore') }}</b><RouterLink to="/homes">{{ $t('nav_homes') }}</RouterLink><RouterLink to="/homes?type=villa">{{ $t('type_villa') }}</RouterLink><RouterLink to="/homes?type=loft">{{ $t('type_loft') }}</RouterLink><RouterLink to="/tour/sika-loft">{{ $t('visit_3d') }}</RouterLink></nav>
    <nav><b>{{ $t('account') }}</b><RouterLink to="/trips">{{ $t('nav_trips') }}</RouterLink><RouterLink to="/saved">{{ $t('nav_saved') }}</RouterLink><RouterLink to="/settings">{{ $t('nav_settings') }}</RouterLink></nav>
    <nav><b>{{ $t('footer_company') }}</b><RouterLink to="/#about">{{ $t('nav_about') }}</RouterLink><RouterLink to="/#contact">{{ $t('nav_contact') }}</RouterLink></nav>
    <p class="soft small end">© {{ new Date().getFullYear() }} Appart 3D. {{ $t('footer_credits') }}</p>
  </div></footer>
</template>
<style scoped>
footer { background: var(--sky); padding: 64px 0 36px; margin-top: 96px } .wrap { display: grid; grid-template-columns: 2fr 1fr 1fr 1fr; gap: 36px } .a { display: grid; gap: 16px; justify-items: start; align-content: start } .a p { max-width: 30ch } nav { display: grid; gap: 9px; align-content: start } nav a { color: var(--soft) } nav a:hover { color: var(--ink) } .end { grid-column: 1/-1; border-top: 1px solid #12303a22; padding-top: 22px }
@media (max-width: 760px) { .wrap { grid-template-columns: 1fr 1fr } .a { grid-column: 1/-1 } }
</style>
