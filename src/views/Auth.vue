<!-- Connexion, inscription et mot de passe oublié. Chaque parcours se termine par un code à 6 chiffres reçu par e-mail. -->
<script setup>
import { computed, nextTick, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Logo from '../components/Logo.vue'
import Icon from '../components/Icon.vue'
import LangPicker from '../components/LangPicker.vue'
import { post } from '../lib/api.js'
import { signIn, toast } from '../lib/store.js'
import { err, i18n, t } from '../lib/i18n.js'
const props = defineProps({ mode: String }), route = useRoute(), router = useRouter()
const form = reactive({ name: '', email: '', password: '' }), busy = ref(false), error = ref(''), see = ref(false)
const step = ref(null), digits = ref(Array(6).fill('')), boxes = ref([]), wait = ref(0)
let clock
const code = computed(() => digits.value.join(''))
const strong = computed(() => form.password.length >= 8 && /[a-z]/i.test(form.password) && /\d/.test(form.password))
watch(() => props.mode, () => { step.value = null; error.value = ''; form.password = '' })
onBeforeUnmount(() => clearInterval(clock))

async function run(fn) { busy.value = true; error.value = ''; try { await fn() } catch (e) { error.value = err(e); if (step.value && e.code === 'code_wrong') { digits.value = Array(6).fill(''); boxes.value[0]?.focus() } } busy.value = false }
function challenge(res) {
  step.value = res; digits.value = Array(6).fill(''); wait.value = res.resend_in
  clearInterval(clock); clock = setInterval(() => { if (--wait.value <= 0) clearInterval(clock) }, 1000)
  nextTick(() => boxes.value[0]?.focus())
}
const submit = () => run(async () => {
  const { email, password, name } = form
  if (props.mode === 'signup') challenge(await post('/auth/register', { name, email, password, language: i18n.lang }))
  else if (props.mode === 'login') challenge(await post('/auth/login', { email, password }))
  else challenge(await post('/auth/forgot', { email }))
})
const resend = () => run(async () => challenge(await post(props.mode === 'forgot' ? '/auth/forgot' : '/auth/resend', props.mode === 'forgot' ? { email: form.email } : { challenge: step.value.challenge })))
const verify = () => run(async () => {
  if (props.mode === 'forgot') { await post('/auth/reset', { challenge: step.value.challenge, code: code.value, password: form.password }); toast(t('password_changed')); return router.push('/login') }
  await signIn(await post('/auth/verify', { challenge: step.value.challenge, code: code.value }))
  const next = String(route.query.next || '')
  router.push(/^\/(?![/\\])/.test(next) ? next : '/homes')      // jamais de redirection vers un autre site
})
function type(i, e) {
  const v = e.target.value.replace(/\D/g, '')
  if (v.length > 1) return fill(v)
  digits.value[i] = v; e.target.value = v
  if (v && i < 5) boxes.value[i + 1].focus()
  auto()
}
function fill(v) { v = v.replace(/\D/g, '').slice(0, 6); digits.value = Array.from({ length: 6 }, (_, i) => v[i] || ''); boxes.value[Math.min(v.length, 5)]?.focus(); auto() }
function auto() { if (code.value.length === 6 && props.mode !== 'forgot' && !busy.value) verify() }
function back(i, e) { if (e.key === 'Backspace' && !digits.value[i] && i) boxes.value[i - 1].focus() }
</script>
<template>
  <main class="frame"><section>
    <img class="bg" src="/img/facade.webp" alt="" />
    <header><RouterLink to="/"><Logo /></RouterLink><LangPicker class="lang" /></header>
    <div class="col">
      <Transition name="fade" mode="out-in">
        <form v-if="!step" :key="mode" class="box" @submit.prevent="submit">
          <div class="hd"><h1>{{ $t(mode + '_title') }}</h1><p>{{ $t(mode + '_text') }}</p></div>
          <label v-if="mode === 'signup'" class="field">{{ $t('full_name') }}<input v-model.trim="form.name" class="input" required minlength="2" maxlength="80" autocomplete="name" /></label>
          <label class="field">{{ $t('email') }}<input v-model.trim="form.email" class="input" type="email" required autocomplete="email" /></label>
          <label v-if="mode !== 'forgot'" class="field">{{ $t('password') }}<span class="pw"><input v-model="form.password" class="input" :type="see ? 'text' : 'password'" required maxlength="128" :autocomplete="mode === 'signup' ? 'new-password' : 'current-password'" /><button type="button" :aria-label="$t('show_password')" :aria-pressed="see" @click="see = !see"><Icon name="eye" /></button></span></label>
          <p v-if="mode === 'signup'" class="small hint" :class="{ ok: strong }"><Icon name="check" size="16" />{{ $t('password_rule') }}</p>
          <RouterLink v-if="mode === 'login'" to="/forgot" class="link fg">{{ $t('forgot') }}</RouterLink>
          <p v-if="error" class="error" role="alert">{{ error }}</p>
          <button class="go" :disabled="busy || (mode === 'signup' && !strong)">{{ busy ? $t('please_wait') : $t(mode + '_button') }}</button>
        </form>
        <form v-else key="code" class="box" @submit.prevent="verify">
          <div class="hd"><h1>{{ $t('code_title') }}</h1><p>{{ $t('code_text') }}<br /><b dir="ltr">{{ step.email }}</b></p></div>
          <div class="six" dir="ltr" @paste.prevent="fill($event.clipboardData.getData('text'))"><input v-for="(d, i) in digits" :key="i" :ref="el => { boxes[i] = el }" class="input" :value="d" inputmode="numeric" :autocomplete="i ? 'off' : 'one-time-code'" :aria-label="$t('digit', { n: i + 1 })" @input="type(i, $event)" @keydown="back(i, $event)" /></div>
          <p v-if="step.dev_code" class="note">{{ $t('dev_code') }} <button type="button" class="link" @click="fill(step.dev_code)">{{ step.dev_code }}</button></p>
          <label v-if="mode === 'forgot'" class="field">{{ $t('new_password') }}<input v-model="form.password" class="input" type="password" required maxlength="128" autocomplete="new-password" /><span class="small hint" :class="{ ok: strong }"><Icon name="check" size="16" />{{ $t('password_rule') }}</span></label>
          <p v-if="error" class="error" role="alert">{{ error }}</p>
          <button class="go" :disabled="busy || code.length < 6 || (mode === 'forgot' && !strong)">{{ busy ? $t('please_wait') : $t('verify') }}</button>
          <div class="row between small"><button type="button" class="link" @click="step = null">{{ $t('back') }}</button><button type="button" class="link" :disabled="wait > 0 || busy" @click="resend">{{ wait > 0 ? $t('resend_in', { n: wait }) : $t('resend') }}</button></div>
        </form>
      </Transition>
      <p class="alt">{{ $t(mode === 'login' ? 'are_you_new' : 'have_account') }} <RouterLink class="link" :to="{ path: mode === 'login' ? '/signup' : '/login', query: route.query }">{{ $t(mode === 'login' ? 'create_account' : 'login') }}</RouterLink></p>
    </div>
  </section></main>
</template>
<style scoped>
.frame { padding: clamp(0px, 2.8vw, 40px); min-height: 100svh; background: linear-gradient(160deg, #a7b2c6, #c3cbd8 50%, #9aa7b6); display: grid } section { position: relative; border-radius: 26px; overflow: hidden; isolation: isolate; background: #eceff4; padding: clamp(22px, 4.4vw, 60px) clamp(18px, 6vw, 88px); display: flex; flex-direction: column } .bg { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 100% 60%; z-index: -1; animation: in 1.8s var(--ease) both; transform-origin: 100% 100% } @keyframes in { from { transform: scale(1.07); opacity: .4 } }
[dir=rtl] .bg { scale: -1 1 } header { display: flex; justify-content: space-between; align-items: center } .lang { background: rgb(255 255 255 / .88); border-radius: 13px; padding: 3px } .col { width: min(420px, 100%); margin-block: auto; padding: 30px 0 } .box { background: #fff; border-radius: 28px; padding: 40px clamp(22px, 4vw, 42px); display: grid; gap: 18px; box-shadow: 0 30px 70px -30px rgb(40 52 70 / .45) } .hd { text-align: center; margin-bottom: 6px } h1 { font-size: 27px; font-weight: 550 } .hd p { color: var(--soft); margin-top: 7px }
.pw { position: relative; display: block } .pw .input { padding-inline-end: 48px } .pw button { position: absolute; inset-block: 0; inset-inline-end: 4px; width: 42px; display: grid; place-items: center } .pw button[aria-pressed=true] { color: var(--blue) } .fg { justify-self: end; font-size: 15px } .go { min-height: 52px; background: #3a4150; color: #fff; border-radius: 8px; font-weight: 550; transition: background .2s } .go:hover:not(:disabled) { background: var(--ink) } .go:disabled { opacity: .55; cursor: not-allowed } .hint { display: flex; align-items: center; gap: 6px; color: var(--faint) } .hint.ok { color: var(--green) }
.six { display: grid; grid-template-columns: repeat(6, 1fr); gap: 8px } .six .input { text-align: center; font-size: 23px; font-weight: 550; padding: 0; min-height: 58px } .alt { text-align: center; margin-top: 24px; color: var(--soft) } .alt .link { color: var(--ink) } button.link:disabled { opacity: .5; text-decoration: none }
@media (max-width: 640px) { section { border-radius: 0 } .bg { object-position: 72% 100%; opacity: .8 } .alt { background: rgb(255 255 255 / .9); border-radius: 99px; padding: 10px 18px } }
</style>
