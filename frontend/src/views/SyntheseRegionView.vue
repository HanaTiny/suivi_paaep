<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api/client'

const route = useRoute()
const id = route.params.id
const data = ref(null)

function fmt(n) {
  return new Intl.NumberFormat('fr-FR').format(n || 0)
}

onMounted(async () => {
  const { data: d } = await api.get(`/api/synthese/regions/${id}`)
  data.value = d
})
</script>

<template>
  <div v-if="data">
    <div class="page-head">
      <div>
        <h1>Synthèse — {{ data.region.nom }}</h1>
        <div class="sub">Suivi foncier par circuit et indicateurs clés</div>
      </div>
      <div class="row-actions">
        <router-link class="btn secondary" to="/regions">Retour</router-link>
      </div>
    </div>

    <div class="kpi-grid">
      <div class="kpi"><div class="value">{{ data.totaux.nb_sites }}</div><div class="label">Sites</div></div>
      <div class="kpi"><div class="value">{{ data.totaux.nb_parcelles }}</div><div class="label">Parcelles</div></div>
      <div class="kpi"><div class="value">{{ fmt(data.totaux.surface_m2) }}</div><div class="label">Surface projet (m²)</div></div>
      <div class="kpi"><div class="value">{{ data.totaux.nb_paps }}</div><div class="label">PAP</div></div>
    </div>

    <div class="card">
      <h2>Synthèse par circuit</h2>
      <table>
        <thead>
          <tr>
            <th>Circuit</th>
            <th class="num">Nb parcelles</th>
            <th class="num">Surface projet (m²)</th>
            <th>Libération au plus tôt (base)</th>
            <th>Libération au plus tard (base)</th>
            <th>Libération (accéléré)</th>
            <th class="num">Gain (j)</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="c in data.par_circuit" :key="c.circuit">
            <td>{{ c.libelle }}</td>
            <td class="num">{{ c.nb_parcelles }}</td>
            <td class="num">{{ fmt(c.surface_m2) }}</td>
            <td>{{ c.liberation_min_base || '-' }}</td>
            <td>{{ c.liberation_max_base || '-' }}</td>
            <td>{{ c.liberation_max_accel || '-' }}</td>
            <td class="num">{{ c.gain_jours ?? '-' }}</td>
          </tr>
          <tr v-if="!data.par_circuit.length"><td colspan="7" class="muted">Aucune parcelle</td></tr>
        </tbody>
      </table>
    </div>

    <div class="card">
      <h2>Indicateurs clés</h2>
      <div class="kpi-grid">
        <div class="kpi danger">
          <div class="value">{{ data.indicateurs.sites_retard_base }}</div>
          <div class="label">Parcelles en retard &gt; 3 mois (base)</div>
        </div>
        <div class="kpi danger">
          <div class="value">{{ data.indicateurs.cessibilite_depassee }}</div>
          <div class="label">Parcelles dont la cessibilité dépasse 1 an (DUP)</div>
        </div>
        <div class="kpi">
          <div class="value">{{ data.indicateurs.date_limite || '-' }}</div>
          <div class="label">Date limite (date butoir)</div>
        </div>
        <div class="kpi">
          <div class="value">{{ data.indicateurs.jours_restants ?? '-' }}</div>
          <div class="label">Jours restants</div>
        </div>
        <div class="kpi">
          <div class="value">{{ data.indicateurs.pap_preidentifiees }}</div>
          <div class="label">PAP pré-identifiées</div>
        </div>
      </div>
    </div>
  </div>
  <div v-else class="muted">Chargement...</div>
</template>
