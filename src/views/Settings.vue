<!-- Réglages du client : profil, préférences, sécurité et suppression du compte. -->
<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import Modal from '../components/Modal.vue'
import { api, post, token } from '../lib/api.js'
import { setCurrency, signOut, store, toast } from '../lib/store.js'
import { date, RATES } from '../lib/format.js'
import { err, i18n, LANGS, setLang, t } from '../lib/i18n.js'
const router = useRouter(), u = store.user, me = reactive({ name: u.name, phone: u.phone }), pw = reactive({ current: '', password: '' }), error = ref(''), devices = ref([]), bye = ref(false), confirm = ref(''), tab = ref('profile')
api('/auth/sessions').then(s => { devices.value = s }).catch(() => {})
const save = async body => { try { store.user = await api('/auth/me', { method: 'PATCH', body }); toast(t('saved_ok')) } catch (e) { toast(err(e), 'bad') } }
const lang = async l => { await setLang(l); save({ language: l }) }
async function change() { error.value = ''; try { await post('/auth/password', pw); pw.current = pw.password = ''; toast(t('password_changed')); devices.value = await api('/auth/sessions') } catch (e) { error.value = err(e) } }
async function out(all) { await signOut(all); router.push('/') }
async function remove() { try { await post('/auth/delete', { password: confirm.value }); token.set(null); dispatchEvent(new Event('a3d:signed-out')); router.push('/'); toast(t('account_deleted')) } catch (e) { toast(err(e), 'bad') } }
const agent = s => [/Edg/.test(s) ? 'Edge' : /OPR/.test(s) ? 'Opera' : /Firefox/.test(s) ? 'Firefox' : /Chrome/.test(s) ? 'Chrome' : /Safari/.test(s) ? 'Safari' : t('device'), /Android/.test(s) ? 'Android' : /iPhone|iPad/.test(s) ? 'iOS' : /Windows/.test(s) ? 'Windows' : /Mac/.test(s) ? 'macOS' : /Linux/.test(s) ? 'Linux' : ''].filter(Boolean).join(' · ')
</script>
<template>
  <main class="wrap"><h1>{{ $t('nav_settings') }}</h1><div class="cols">
    <nav><button v-for="[k, ic] in [['profile', 'user'], ['preferences', 'globe'], ['security', 'lock']]" :key="k" :class="{ on: tab === k }" @click="tab = k"><Icon :name="ic" />{{ $t(k) }}</button><button @click="out(false)"><Icon name="out" />{{ $t('sign_out') }}</button></nav>
    <div>
      <form v-if="tab === 'profile'" class="card" @submit.prevent="save({ ...me })"><h2>{{ $t('profile') }}</h2><label class="field">{{ $t('full_name') }}<input v-model.trim="me.name" class="input" required minlength="2" maxlength="80" autocomplete="name" /></label><label class="field">{{ $t('email') }}<input class="input" :value="store.user.email" disabled /></label><label class="field">{{ $t('phone') }}<input v-model.trim="me.phone" class="input" type="tel" maxlength="30" pattern="[0-9 +().\-]*" autocomplete="tel" /></label><button class="btn dark">{{ $t('save_changes') }}</button></form>
      <div v-else-if="tab === 'preferences'" class="card"><h2>{{ $t('preferences') }}</h2><label class="field">{{ $t('language') }}<select class="input" :value="i18n.lang" @change="lang($event.target.value)"><option v-for="[c, n] in LANGS" :key="c" :value="c">{{ n }}</option></select></label><label class="field">{{ $t('currency') }}<select class="input" :value="store.currency" @change="setCurrency($event.target.value)"><option v-for="(_, c) in RATES" :key="c">{{ c }}</option></select></label><p class="small soft">{{ $t('currency_note') }}</p><label class="row between sw"><span>{{ $t('email_receipts') }}</span><input class="switch" type="checkbox" role="switch" :checked="store.user.notify_email" @change="save({ notify_email: $event.target.checked })" /></label></div>
      <template v-else><form class="card" @submit.prevent="change"><h2>{{ $t('password') }}</h2><p class="note">{{ $t('otp_note') }}</p><label class="field">{{ $t('current_password') }}<input v-model="pw.current" class="input" type="password" required autocomplete="current-password" /></label><label class="field">{{ $t('new_password') }}<input v-model="pw.password" class="input" type="password" required minlength="8" maxlength="128" autocomplete="new-password" /></label><p class="small soft">{{ $t('password_rule') }}</p><p v-if="error" class="error" role="alert">{{ error }}</p><button class="btn dark">{{ $t('change_password') }}</button></form>
        <div class="card"><h2>{{ $t('devices') }}</h2><p v-for="(d, i) in devices" :key="i" class="row between dv"><span>{{ agent(d.agent) }}</span><span v-if="d.current" class="chip on">{{ $t('this_device') }}</span><span v-else class="small soft">{{ date(d.created_at) }}</span></p><button class="btn ghost" @click="out(true)">{{ $t('sign_out_all') }}</button></div>
        <div class="card"><h2>{{ $t('delete_account') }}</h2><p class="soft">{{ $t('delete_text') }}</p><button class="btn red" @click="bye = true">{{ $t('delete_account') }}</button></div></template>
    </div></div>
    <Modal v-if="bye" :title="$t('delete_account')" @close="bye = false"><form class="dl" @submit.prevent="remove"><p>{{ $t('delete_text') }}</p><label class="field">{{ $t('password') }}<input v-model="confirm" class="input" type="password" required autocomplete="current-password" /></label><button class="btn red">{{ $t('delete_account') }}</button></form></Modal>
  </main>
</template>
<style scoped>
main { padding-top: 42px; min-height: 60vh } h1 { font-size: clamp(32px, 4vw, 46px); margin-bottom: 30px } h2 { font-size: 23px; font-weight: 550 } .cols { display: grid; grid-template-columns: 240px minmax(0, 620px); gap: 48px; align-items: start } nav { display: grid; gap: 4px } nav button { display: flex; gap: 12px; padding: 12px 15px; border-radius: 12px; align-items: center } nav button:hover { background: var(--mist) } nav .on { background: var(--sky); font-weight: 550 } .card { display: grid; gap: 18px; justify-items: start; padding: 30px } .card > * { width: 100% } .card > .btn, .dl .btn { width: auto; justify-self: start } .card + .card { margin-top: 20px } .sw { border-top: 1px solid var(--line); padding-top: 18px } .dv { border-bottom: 1px solid var(--line); padding-bottom: 12px } .dl { display: grid; gap: 16px }
@media (max-width: 800px) { .cols { grid-template-columns: 1fr; gap: 22px } nav { display: flex; overflow-x: auto } nav button { white-space: nowrap; flex: none } .card { padding: 20px } }
</style>
