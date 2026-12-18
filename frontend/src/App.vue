<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from './stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const isLogin = computed(() => route.name === 'login')

function logout() {
  auth.logout()
  router.push({ name: 'login' })
}
</script>

<template>
  <router-view v-if="isLogin" />
  <div v-else class="layout">
    <aside class="sidebar">
      <div class="brand">
        <span class="logo">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M3 3v18h18" />
            <path d="M7 14l3.2-3.2 2.8 2.8L18 8" />
            <path d="M18 8h-3.2M18 8v3.2" />
          </svg>
        </span>
        <span class="brand-text">
          Suivi Foncier PAAEP
          <small>DAO &amp; Foncier AEP</small>
        </span>
      </div>

      <nav>
        <router-link to="/">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <rect x="3" y="3" width="7" height="9" rx="1.5" /><rect x="14" y="3" width="7" height="5" rx="1.5" />
            <rect x="14" y="12" width="7" height="9" rx="1.5" /><rect x="3" y="16" width="7" height="5" rx="1.5" />
          </svg>
          <span>Tableau de bord</span>
        </router-link>
        <router-link to="/dashboard-dao">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M3 3v18h18" /><path d="M7 16v-5M12 16V8M17 16v-3" />
          </svg>
          <span>Tableau de bord DAO</span>
        </router-link>
        <router-link to="/carte">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M9 20l-6-3V4l6 3 6-3 6 3v13l-6-3-6 3z" /><path d="M9 7v13M15 4v13" />
          </svg>
          <span>Cartographie</span>
        </router-link>
        <router-link to="/daos">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M14 2H7a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7z" /><path d="M14 2v5h5" />
            <path d="M9 13h6M9 17h6" />
          </svg>
          <span>DAO</span>
        </router-link>
        <router-link to="/regions">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3z" /><path d="M9 3v15M15 6v15" />
          </svg>
          <span>Synthèse régions</span>
        </router-link>
        <router-link to="/referentiel-foncier">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" /><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
            <path d="M8 7h8M8 11h6" />
          </svg>
          <span>Référentiel foncier</span>
        </router-link>
        <router-link to="/alertes">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z" />
            <path d="M12 9v4M12 17h.01" />
          </svg>
          <span>Alertes</span>
        </router-link>
        <router-link to="/rapport">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <rect x="3" y="4" width="18" height="17" rx="2" /><path d="M3 9h18M8 2v4M16 2v4" />
            <path d="M8 14h8M8 17h5" />
          </svg>
          <span>Rapport hebdo</span>
        </router-link>
        <router-link v-if="auth.isAdmin" to="/utilisateurs">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" />
            <path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13A4 4 0 0 1 16 11" />
          </svg>
          <span>Utilisateurs</span>
        </router-link>
      </nav>

      <div class="spacer"></div>
      <div class="userbox">
        <span class="name">{{ auth.user?.nom_complet || auth.user?.username }}</span>
        <span class="role">{{ auth.user?.role }}</span>
        <button class="btn secondary small" @click="logout">Deconnexion</button>
      </div>
    </aside>

    <main class="main">
      <router-view />
    </main>
  </div>
</template>
