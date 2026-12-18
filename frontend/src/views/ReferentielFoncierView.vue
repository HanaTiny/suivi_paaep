<script setup>
import { computed, onMounted, ref } from 'vue'
import api from '../api/client'

const statuts = ref([])
const etapes = ref([])
const vigilance = ref([])
const loading = ref(true)
const selectedCircuit = ref('')
const source = ref('ref_procedures')

const circuits = computed(() => [...new Set(etapes.value.filter((e) => e.source === source.value).map((e) => e.circuit))])
const etapesFiltrees = computed(() =>
  etapes.value.filter((e) => e.source === source.value && (!selectedCircuit.value || e.circuit === selectedCircuit.value))
)

function circuitBadge(c) {
  return { EXP: 'red', AFF: 'teal', COL: 'blue', DPU: 'gold', ADET: 'gray', DPE: 'teal', COMMUNAL: 'blue', MILITAIRE: 'orange' }[c] || 'gray'
}
function critBadge(c) {
  const v = (c || '').toLowerCase()
  if (v.includes('critique')) return 'red'
  if (v.includes('élevé') || v.includes('eleve')) return 'orange'
  if (v.includes('moyen')) return 'gold'
  return 'green'
}

onMounted(async () => {
  try {
    const [s, e, v] = await Promise.all([
      api.get('/api/ref/statuts-juridiques'),
      api.get('/api/ref/circuit-etapes'),
      api.get('/api/vigilance'),
    ])
    statuts.value = s.data
    etapes.value = e.data
    vigilance.value = v.data
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>Référentiel foncier</h1>
        <div class="sub">Statut juridique → nature du bien → circuit de procédure, étapes et points de vigilance</div>
      </div>
    </div>

    <div v-if="loading" class="muted">Chargement...</div>
    <template v-else>
      <div class="card">
        <h2>Statut juridique, nature du bien et circuit</h2>
        <table>
          <thead><tr><th>Statut juridique</th><th>Nature du bien</th><th>Circuit</th></tr></thead>
          <tbody>
            <tr v-for="s in statuts" :key="s.id">
              <td class="strong">{{ s.statut }}</td>
              <td>{{ s.nature_bien }}</td>
              <td><span class="badge" :class="circuitBadge(s.circuit)">{{ s.circuit }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <div class="filters">
          <div class="field"><label>Source</label>
            <select v-model="source">
              <option value="ref_procedures">Référentiel officiel</option>
              <option value="simulation">Simulation (Mahajanga)</option>
            </select>
          </div>
          <div class="field"><label>Circuit</label>
            <select v-model="selectedCircuit">
              <option value="">Tous</option>
              <option v-for="c in circuits" :key="c" :value="c">{{ c }}</option>
            </select>
          </div>
        </div>
        <table>
          <thead>
            <tr>
              <th>Circuit</th><th class="num">Rang</th><th>Code</th><th>Étape</th>
              <th class="num">% avancement</th><th class="num">Durée base</th><th class="num">Durée accél.</th>
              <th>Responsable</th><th>Référence</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="e in etapesFiltrees" :key="e.id">
              <td><span class="badge" :class="circuitBadge(e.circuit)">{{ e.circuit }}</span></td>
              <td class="num">{{ e.rang }}</td>
              <td class="ref">{{ e.code }}</td>
              <td>{{ e.libelle }}</td>
              <td class="num">{{ e.pct_avancement != null ? Math.round(e.pct_avancement * 100) + '%' : '-' }}</td>
              <td class="num">{{ e.duree_jours_base ?? '-' }}</td>
              <td class="num">{{ e.duree_jours_accel ?? '-' }}</td>
              <td class="muted">{{ e.responsable || '-' }}</td>
              <td class="muted">{{ e.reference || '-' }}</td>
            </tr>
            <tr v-if="!etapesFiltrees.length"><td colspan="9" class="empty-state">Aucune étape</td></tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <h2>Points de vigilance et actions</h2>
        <table>
          <thead><tr><th class="num">#</th><th>Criticité</th><th>Constat</th><th>Risque</th><th>Action</th><th>Pièce</th><th>Acteur</th></tr></thead>
          <tbody>
            <tr v-for="v in vigilance" :key="v.id">
              <td class="num">{{ v.ordre }}</td>
              <td><span class="badge" :class="critBadge(v.criticite)">{{ v.criticite }}</span></td>
              <td>{{ v.constat }}</td>
              <td class="muted">{{ v.risque }}</td>
              <td>{{ v.action }}</td>
              <td class="muted">{{ v.piece || '-' }}</td>
              <td class="muted">{{ v.acteur || '-' }}</td>
            </tr>
            <tr v-if="!vigilance.length"><td colspan="7" class="empty-state">Aucune donnée</td></tr>
          </tbody>
        </table>
      </div>
    </template>
  </div>
</template>
