// v-reveal : l'élément monte doucement quand il entre à l'écran. Visible d'emblée si l'utilisateur réduit les animations.
const still = matchMedia('(prefers-reduced-motion: reduce)').matches
const io = still ? null : new IntersectionObserver(list => {
  for (const e of list) if (e.isIntersecting) { e.target.classList.add('seen'); io.unobserve(e.target) }
}, { rootMargin: '0px 0px -8% 0px' })
export const reveal = {
  mounted(el, { value }) {
    if (still) return
    if (value) el.style.transitionDelay = value + 'ms'
    el.classList.add('rise'); io.observe(el)
  },
  unmounted: el => io?.unobserve(el),
}
