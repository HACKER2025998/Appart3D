// Pages de l'application. meta.auth : connexion obligatoire ; meta.admin : réservé aux administrateurs.
import { createRouter, createWebHistory } from 'vue-router'
import Landing from './views/Landing.vue'
import { store, session } from './lib/store.js'

const router = createRouter({
  history: createWebHistory(),
  scrollBehavior: (to, from, saved) => saved || (to.hash ? { el: to.hash, behavior: 'smooth', top: 20 } : to.path === from.path ? undefined : { top: 0 }),
  routes: [
    { path: '/', component: Landing, meta: { bare: true } },
    { path: '/homes', component: () => import('./views/Search.vue'), meta: { wide: true } },
    { path: '/homes/:slug', component: () => import('./views/HomePage.vue') },
    { path: '/tour/:slug', component: () => import('./views/Tour.vue'), meta: { bare: true, solo: true } },
    { path: '/checkout/:id', component: () => import('./views/Checkout.vue'), meta: { auth: true } },
    { path: '/trips', component: () => import('./views/Trips.vue'), meta: { auth: true } },
    { path: '/saved', component: () => import('./views/Saved.vue'), meta: { auth: true } },
    { path: '/settings', component: () => import('./views/Settings.vue'), meta: { auth: true } },
    { path: '/admin/:section?', component: () => import('./views/Admin.vue'), meta: { auth: true, admin: true, wide: true } },
    ...['login', 'signup', 'forgot'].map(p => ({ path: '/' + p, component: () => import('./views/Auth.vue'), props: { mode: p }, meta: { bare: true, solo: true } })),
    { path: '/:rest(.*)', redirect: '/' },
  ],
})

router.beforeEach(async to => {
  if (!to.meta.auth) return
  await session.ready
  if (!store.user) return { path: '/login', query: { next: to.fullPath } }
  if (to.meta.admin && !store.user.is_admin) return '/'
})

export default router
