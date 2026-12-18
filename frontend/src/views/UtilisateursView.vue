<script setup>
import { onMounted, reactive, ref } from 'vue'
import api from '../api/client'

const users = ref([])
const showForm = ref(false)
const error = ref('')
const ROLES = ['ADMIN', 'UGP', 'MEAH', 'JIRAMA', 'TASK_FORCE', 'LECTEUR']

const form = reactive({ username: '', password: '', nom_complet: '', email: '', role: 'LECTEUR', organisation: '' })

async function load() {
  const { data } = await api.get('/api/utilisateurs')
  users.value = data
}

async function save() {
  error.value = ''
  try {
    await api.post('/api/utilisateurs', { ...form })
    Object.assign(form, { username: '', password: '', nom_complet: '', email: '', role: 'LECTEUR', organisation: '' })
    showForm.value = false
    await load()
  } catch (e) {
    error.value = e.response?.data?.detail || 'Erreur'
  }
}

async function toggle(u) {
  await api.put(`/api/utilisateurs/${u.id}`, { is_active: !u.is_active })
  await load()
}

onMounted(load)
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>Utilisateurs</h1>
        <div class="sub">Comptes et roles (Administrateur, UGP, MEAH, JIRAMA, Task Force, Lecteur)</div>
      </div>
      <button class="btn" @click="showForm = !showForm">+ Nouvel utilisateur</button>
    </div>

    <div v-if="showForm" class="card">
      <h2>Nouvel utilisateur</h2>
      <div v-if="error" class="error">{{ error }}</div>
      <div class="form-grid">
        <div class="field"><label>Identifiant *</label><input v-model="form.username" /></div>
        <div class="field"><label>Mot de passe *</label><input v-model="form.password" type="password" /></div>
        <div class="field"><label>Nom complet</label><input v-model="form.nom_complet" /></div>
        <div class="field"><label>Email</label><input v-model="form.email" /></div>
        <div class="field"><label>Role</label>
          <select v-model="form.role"><option v-for="r in ROLES" :key="r" :value="r">{{ r }}</option></select>
        </div>
        <div class="field"><label>Organisation</label><input v-model="form.organisation" /></div>
      </div>
      <div style="margin-top: 14px" class="row-actions">
        <button class="btn success" @click="save">Créer</button>
        <button class="btn secondary" @click="showForm = false">Annuler</button>
      </div>
    </div>

    <div class="card">
      <table>
        <thead><tr><th>Identifiant</th><th>Nom</th><th>Role</th><th>Organisation</th><th>Actif</th><th></th></tr></thead>
        <tbody>
          <tr v-for="u in users" :key="u.id">
            <td>{{ u.username }}</td>
            <td>{{ u.nom_complet }}</td>
            <td><span class="badge blue">{{ u.role }}</span></td>
            <td>{{ u.organisation }}</td>
            <td><span class="badge" :class="u.is_active ? 'green' : 'gray'">{{ u.is_active ? 'oui' : 'non' }}</span></td>
            <td><button class="btn secondary small" @click="toggle(u)">{{ u.is_active ? 'Desactiver' : 'Activer' }}</button></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
