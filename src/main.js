// Démarrage : polices, styles, routeur, traduction puis montage de l'application.
import { createApp } from 'vue'
import '@fontsource-variable/figtree'
import 'leaflet/dist/leaflet.css'
import './styles/base.css'
import App from './App.vue'
import router from './router.js'
import { i18n } from './lib/i18n.js'
import { restore } from './lib/store.js'
import { reveal } from './lib/reveal.js'

await i18n.ready
restore()
createApp(App).use(router).use(i18n).directive('reveal', reveal).mount('#app')
