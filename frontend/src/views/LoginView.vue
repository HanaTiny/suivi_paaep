<script setup>
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const username = ref('admin')
const password = ref('admin123')
const error = ref('')
const loading = ref(false)

async function submit() {
  error.value = ''
  loading.value = true
  try {
    await auth.login(username.value, password.value)
    router.push(route.query.redirect || '/')
  } catch (e) {
    error.value = e.response?.data?.detail || 'Echec de connexion'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-page">
    <div class="login-card">
      <div class="login-head">
        <div class="login-logo">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M3 3v18h18" />
            <path d="M7 14l3.2-3.2 2.8 2.8L18 8" />
            <path d="M18 8h-3.2M18 8v3.2" />
          </svg>
        </div>
        <h1>Suivi Foncier PAAEP</h1>
        <p class="login-sub">DAO &amp; Foncier AEP</p>
      </div>

      <div v-if="error" class="error">{{ error }}</div>

      <form @submit.prevent="submit">
        <div class="field">
          <label>Nom d'utilisateur</label>
          <input v-model="username" autocomplete="username" required />
        </div>
        <div class="field">
          <label>Mot de passe</label>
          <input v-model="password" type="password" autocomplete="current-password" required />
        </div>
        <button class="btn" style="width: 100%; margin-top: 8px" :disabled="loading">
          {{ loading ? 'Connexion...' : 'Se connecter' }}
        </button>
      </form>

      <div class="login-hint">Compte de démonstration : <strong>admin</strong> / <strong>admin123</strong></div>
    </div>
  </div>
</template>
