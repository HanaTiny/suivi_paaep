<script setup>
import { computed, onMounted, ref } from 'vue'
import api from '../api/client'

const alertes = ref([])
const loading = ref(false)
const typeFilter = ref('')

const filtered = computed(() =>
  typeFilter.value ? alertes.value.filter((a) => a.type_alerte === typeFilter.value) : alertes.value
)

const TYPES = ['RETARD', 'ECHEANCE_PROCHE', 'SANS_MAJ']
const badgeClass = (t) => ({ RETARD: 'red', ECHEANCE_PROCHE: 'orange', SANS_MAJ: 'gray' }[t] || 'gray')

async function load() {
  loading.value = true
  try {
    const { data } = await api.get('/api/alertes')
    alertes.value = data
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>Alertes</h1>
        <div class="sub">Jalons en retard, echeances proches, dossiers sans mise a jour</div>
      </div>
      <button class="btn secondary" @click="load">Actualiser</button>
    </div>

    <div class="card">
      <div class="filters">
        <div class="field">
          <label>Type d'alerte</label>
          <select v-model="typeFilter">
            <option value="">Toutes</option>
            <option v-for="t in TYPES" :key="t" :value="t">{{ t }}</option>
          </select>
        </div>
      </div>

      <table>
        <thead>
          <tr><th>Site</th><th>Etape</th><th>Type</th><th>Date prevue</th><th>Statut</th></tr>
        </thead>
        <tbody>
          <tr v-for="a in filtered" :key="a.etape_id">
            <td><router-link :to="`/sites/${a.site_id}`">{{ a.site }}</router-link></td>
            <td>{{ a.etape }}</td>
            <td><span class="badge" :class="badgeClass(a.type_alerte)">{{ a.type_alerte }}</span></td>
            <td>{{ a.date_prevue }}</td>
            <td>{{ a.statut }}</td>
          </tr>
          <tr v-if="!filtered.length && !loading"><td colspan="5" class="muted">Aucune alerte</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
