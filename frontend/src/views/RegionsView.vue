<script setup>
import { onMounted, ref } from 'vue'
import api from '../api/client'

const regions = ref([])
const loading = ref(false)

function fmt(n) {
  return new Intl.NumberFormat('fr-FR').format(n || 0)
}

onMounted(async () => {
  loading.value = true
  try {
    const { data } = await api.get('/api/synthese/regions')
    regions.value = data
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>Synthèse par région</h1>
        <div class="sub">Sites, parcelles et surfaces — cliquez sur une région pour la synthèse détaillée</div>
      </div>
    </div>

    <div class="card">
      <table class="table-hover">
        <thead>
          <tr>
            <th>Région</th>
            <th class="num">Sites</th>
            <th class="num">Parcelles</th>
            <th class="num">Surface projet (m²)</th>
            <th class="actions-col"></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in regions" :key="r.id">
            <td><router-link :to="`/regions/${r.id}`">{{ r.nom }}</router-link></td>
            <td class="num">{{ r.nb_sites }}</td>
            <td class="num">{{ r.nb_parcelles }}</td>
            <td class="num">{{ fmt(r.surface_m2) }}</td>
            <td class="actions-col">
              <router-link class="btn secondary small" :to="`/regions/${r.id}`">Synthèse</router-link>
            </td>
          </tr>
          <tr v-if="!regions.length && !loading"><td colspan="5" class="muted">Aucune donnée</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
