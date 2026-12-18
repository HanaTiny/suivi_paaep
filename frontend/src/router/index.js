import { createRouter, createWebHashHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const routes = [
  { path: '/login', name: 'login', component: () => import('../views/LoginView.vue') },
  { path: '/', name: 'dashboard', component: () => import('../views/DashboardView.vue'), meta: { auth: true } },
  { path: '/dashboard-dao', name: 'dao-dashboard', component: () => import('../views/DaoDashboardView.vue'), meta: { auth: true } },
  { path: '/carte', name: 'carte', component: () => import('../views/CarteView.vue'), meta: { auth: true } },
  { path: '/daos', name: 'daos', component: () => import('../views/DaosView.vue'), meta: { auth: true } },
  { path: '/daos/:id', name: 'dao-detail', component: () => import('../views/DaoDetailView.vue'), meta: { auth: true } },
  { path: '/sites', name: 'sites', component: () => import('../views/SitesView.vue'), meta: { auth: true } },
  { path: '/sites/:id', name: 'site-detail', component: () => import('../views/SiteDetailView.vue'), meta: { auth: true } },
  { path: '/parcelles', name: 'parcelles', component: () => import('../views/ParcellesView.vue'), meta: { auth: true } },
  { path: '/paps', name: 'paps', component: () => import('../views/PapsView.vue'), meta: { auth: true } },
  { path: '/regions', name: 'regions', component: () => import('../views/RegionsView.vue'), meta: { auth: true } },
  { path: '/regions/:id', name: 'synthese-region', component: () => import('../views/SyntheseRegionView.vue'), meta: { auth: true } },
  { path: '/referentiel-foncier', name: 'referentiel-foncier', component: () => import('../views/ReferentielFoncierView.vue'), meta: { auth: true } },
  { path: '/alertes', name: 'alertes', component: () => import('../views/AlertesView.vue'), meta: { auth: true } },
  { path: '/rapport', name: 'rapport', component: () => import('../views/RapportHebdoView.vue'), meta: { auth: true } },
  { path: '/sites/:id/fiche', name: 'fiche-site', component: () => import('../views/FicheSiteView.vue'), meta: { auth: true } },
  { path: '/utilisateurs', name: 'utilisateurs', component: () => import('../views/UtilisateursView.vue'), meta: { auth: true, admin: true } },
]

const router = createRouter({
  history: createWebHashHistory(),
  routes,
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.meta.auth && !auth.isAuthenticated) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.meta.admin && !auth.isAdmin) {
    return { name: 'dashboard' }
  }
  if (to.name === 'login' && auth.isAuthenticated) {
    return { name: 'dashboard' }
  }
  return true
})

export default router
