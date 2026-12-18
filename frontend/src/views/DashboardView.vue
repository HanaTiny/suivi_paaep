<script setup>
import { onMounted, ref } from 'vue'
import api from '../api/client'

const resume = ref(null)
const parDao = ref([])
const loading = ref(true)

function fmtMoney(v) {
  return new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 1 }).format(v || 0) + ' M$'
}

async function load() {
  loading.value = true
  try {
    const [r, d] = await Promise.all([
      api.get('/api/dashboard/resume'),
      api.get('/api/dashboard/par-dao'),
    ])
    resume.value = r.data
    parDao.value = d.data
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
        <h1>Tableau de bord</h1>
        <div class="sub">Pilotage par DAO - statistiques globales</div>
      </div>
      <button class="btn secondary" @click="load">Actualiser</button>
    </div>

    <div v-if="loading" class="muted">Chargement...</div>
    <template v-else-if="resume">
      <div class="kpi-grid">
        <div class="kpi">
          <div class="kpi-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H7a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7z" /><path d="M14 2v5h5" /></svg>
          </div>
          <div><div class="value">{{ resume.nb_daos }}</div><div class="label">DAO</div></div>
        </div>
        <div class="kpi">
          <div class="kpi-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s7-6.2 7-11a7 7 0 1 0-14 0c0 4.8 7 11 7 11z" /><circle cx="12" cy="10" r="2.5" /></svg>
          </div>
          <div><div class="value">{{ resume.nb_sites }}</div><div class="label">Sites</div></div>
        </div>
        <div class="kpi">
          <div class="kpi-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2" /><path d="M3 9h18M9 21V9" /></svg>
          </div>
          <div><div class="value">{{ resume.nb_parcelles }}</div><div class="label">Parcelles</div></div>
        </div>
        <div class="kpi">
          <div class="kpi-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M22 21v-2a4 4 0 0 0-3-3.87" /></svg>
          </div>
          <div><div class="value">{{ resume.nb_paps }}</div><div class="label">PAP ({{ resume.nb_pap_payees }} payées)</div></div>
        </div>
        <div class="kpi success">
          <div class="kpi-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18" /><path d="M7 14l3.2-3.2 2.8 2.8L18 8" /></svg>
          </div>
          <div><div class="value">{{ new Intl.NumberFormat('fr-FR').format(resume.surface_projet_m2 || 0) }}</div><div class="label">Surface projet (m²)</div></div>
        </div>
        <div class="kpi gold">
          <div class="kpi-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2v20M17 6.5c0-2-2.2-3.5-5-3.5S7 4.5 7 6.5 9.2 10 12 10s5 1.5 5 3.5S14.8 17 12 17s-5-1.5-5-3.5" /></svg>
          </div>
          <div><div class="value">{{ fmtMoney(resume.montant_total_usd) }}</div><div class="label">Montant total (M$)</div></div>
        </div>
        <div class="kpi danger">
          <div class="kpi-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z" /><path d="M12 9v4M12 17h.01" /></svg>
          </div>
          <div><div class="value">{{ resume.nb_alertes }}</div><div class="label">Alertes</div></div>
        </div>
        <div class="kpi warning">
          <div class="kpi-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" /></svg>
          </div>
          <div><div class="value">{{ resume.nb_plaintes_ouvertes }}</div><div class="label">Plaintes ouvertes</div></div>
        </div>
      </div>

      <div class="two-col">
        <div class="card">
          <h2>Parcelles par statut juridique</h2>
          <table>
            <tbody>
              <tr v-for="(n, k) in resume.par_statut_juridique" :key="k">
                <td>{{ k }}</td>
                <td style="text-align: right"><strong>{{ n }}</strong></td>
              </tr>
              <tr v-if="!Object.keys(resume.par_statut_juridique || {}).length"><td class="muted">Aucune donnee</td></tr>
            </tbody>
          </table>
        </div>
        <div class="card">
          <h2>Parcelles par circuit</h2>
          <table>
            <tbody>
              <tr v-for="(n, k) in resume.par_circuit" :key="k">
                <td>{{ k }}</td>
                <td style="text-align: right"><strong>{{ n }}</strong></td>
              </tr>
              <tr v-if="!Object.keys(resume.par_circuit || {}).length"><td class="muted">Aucune donnee</td></tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h2>Sites par region</h2>
        <table>
          <tbody>
            <tr v-for="(n, k) in resume.par_region" :key="k">
              <td>{{ k }}</td>
              <td style="text-align: right"><strong>{{ n }}</strong></td>
            </tr>
            <tr v-if="!Object.keys(resume.par_region).length"><td class="muted">Aucune donnee</td></tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <h2>Statistiques par DAO</h2>
        <table>
          <thead>
            <tr>
              <th>N&deg;</th><th>Intitule</th><th>Zone</th><th>Montant</th>
              <th>Sites</th><th>Avancement</th><th>Alertes</th><th>Statut</th><th></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="d in parDao" :key="d.id">
              <td><router-link :to="`/daos/${d.id}`">{{ d.numero }}</router-link></td>
              <td>{{ d.intitule }}</td>
              <td>{{ d.zone }}</td>
              <td>{{ fmtMoney(d.montant_usd) }}</td>
              <td>{{ d.nb_sites }}</td>
              <td>
                <div class="progress" :title="d.avancement_moyen + '%'"><span :style="{ width: d.avancement_moyen + '%' }"></span></div>
              </td>
              <td><span v-if="d.nb_alertes" class="badge red">{{ d.nb_alertes }}</span><span v-else class="muted">-</span></td>
              <td><span class="badge blue">{{ d.statut_contrat }}</span></td>
              <td><router-link class="btn secondary small" :to="`/dashboard-dao?dao_id=${d.id}`">Détail</router-link></td>
            </tr>
            <tr v-if="!parDao.length"><td colspan="9" class="muted">Aucun DAO</td></tr>
          </tbody>
        </table>
      </div>
    </template>
  </div>
</template>
