<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api/client'

const route = useRoute()
const daos = ref([])
const selectedId = ref('')
const data = ref(null)
const loading = ref(false)
const error = ref('')

const selectedDao = computed(() => daos.value.find((d) => d.id === Number(selectedId.value)) || null)

function fmtMoney(v) {
  return new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 1 }).format(v || 0) + ' M$'
}
function fmtNum(v) {
  return new Intl.NumberFormat('fr-FR').format(v || 0)
}
function fmtDate(v) {
  if (!v) return '-'
  return new Date(v).toLocaleDateString('fr-FR')
}
function criticiteBadge(niveau) {
  return {
    Critique: 'red',
    'Élevé': 'orange',
    Moyen: 'gold',
    Faible: 'green',
  }[niveau] || 'gray'
}
function criticiteKpi(niveau) {
  return {
    Critique: 'danger',
    'Élevé': 'warning',
    Moyen: 'gold',
    Faible: 'success',
  }[niveau] || ''
}
function statutLabel(s) {
  return {
    a_lancer: 'À lancer',
    en_cours: 'En cours',
    signe: 'Signé',
    termine: 'Terminé',
    annule: 'Annulé',
    offres_remises: 'Offre remise',
  }[s] || s || '-'
}

async function loadDaos() {
  const { data: list } = await api.get('/api/daos')
  daos.value = list
  if (route.query.dao_id) {
    selectedId.value = Number(route.query.dao_id)
  }
  if (!selectedId.value && list.length) {
    const best = list.reduce((a, b) => ((b.nb_sites || 0) > (a.nb_sites || 0) ? b : a), list[0])
    selectedId.value = best.id
  }
  if (selectedId.value) await loadDetail()
}

async function loadDetail() {
  if (!selectedId.value) return
  loading.value = true
  error.value = ''
  try {
    const { data: d } = await api.get(`/api/dashboard/dao/${selectedId.value}`)
    data.value = d
  } catch (e) {
    error.value = e.response?.data?.detail || 'Erreur lors du chargement du DAO'
    data.value = null
  } finally {
    loading.value = false
  }
}

onMounted(loadDaos)
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>Tableau de bord DAO</h1>
        <div class="sub">Sélectionnez un DAO pour voir sa situation : avancement, criticité, sites, parcelles, lots et PAP</div>
      </div>
      <div class="row-actions">
        <select v-model="selectedId" style="min-width: 320px" @change="loadDetail">
          <option value="">— Choisir un DAO —</option>
          <option v-for="d in daos" :key="d.id" :value="d.id">
            {{ d.numero }} — {{ d.intitule }}
          </option>
        </select>
        <button class="btn secondary" :disabled="!selectedId || loading" @click="loadDetail">Actualiser</button>
      </div>
    </div>

    <div v-if="error" class="error">{{ error }}</div>
    <div v-if="loading" class="muted">Chargement...</div>

    <template v-else-if="data">
      <div class="card banner-head" style="display: flex; justify-content: space-between; gap: 18px; flex-wrap: wrap">
        <div>
          <h2 style="margin-bottom: 6px">{{ data.dao.numero }} — {{ data.dao.intitule }}</h2>
          <div class="muted">
            {{ data.dao.zone || 'Zone non renseignée' }}
            · {{ statutLabel(data.dao.statut_contrat) }}
            · {{ fmtMoney(data.dao.montant_usd) }}
            · Durée : {{ data.dao.duree_travaux || '-' }}
          </div>
          <div class="muted" style="margin-top: 4px">
            Lancement prévu : {{ fmtDate(data.dao.date_lancement_prevue) }}
            · Offres : {{ fmtDate(data.dao.date_remise_offres) }}
            · Signature : {{ fmtDate(data.dao.date_signature_contrat) }}
          </div>
        </div>
        <router-link class="btn secondary small" :to="`/daos/${data.dao.id}`">Ouvrir la fiche DAO</router-link>
      </div>

      <div class="kpi-grid">
        <div class="kpi success">
          <div class="kpi-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18" /><path d="M7 14l3.2-3.2 2.8 2.8L18 8" /></svg>
          </div>
          <div style="flex: 1">
            <div class="value">{{ data.avancement_pct }}%</div>
            <div class="label">Avancement</div>
            <div class="progress" style="margin-top: 8px" :title="data.avancement_pct + '%'"><span :style="{ width: data.avancement_pct + '%' }"></span></div>
          </div>
        </div>
        <div class="kpi" :class="criticiteKpi(data.criticite.niveau)">
          <div class="kpi-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z" /><path d="M12 9v4M12 17h.01" /></svg>
          </div>
          <div>
            <div class="value">{{ data.criticite.niveau }}</div>
            <div class="label">Criticité · score {{ data.criticite.score }}</div>
          </div>
        </div>
        <div class="kpi">
          <div class="kpi-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s7-6.2 7-11a7 7 0 1 0-14 0c0 4.8 7 11 7 11z" /><circle cx="12" cy="10" r="2.5" /></svg>
          </div>
          <div><div class="value">{{ data.nb_sites }}</div><div class="label">Sites</div></div>
        </div>
        <div class="kpi">
          <div class="kpi-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2" /><path d="M3 9h18M9 21V9" /></svg>
          </div>
          <div><div class="value">{{ data.nb_parcelles }}</div><div class="label">Parcelles</div></div>
        </div>
        <div class="kpi">
          <div class="kpi-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.7l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.7l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z" /></svg>
          </div>
          <div><div class="value">{{ data.nb_lots }}</div><div class="label">Lots</div></div>
        </div>
        <div class="kpi">
          <div class="kpi-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M22 21v-2a4 4 0 0 0-3-3.87" /></svg>
          </div>
          <div><div class="value">{{ data.paps.total }}</div><div class="label">PAP ({{ data.paps.payes }} payés)</div></div>
        </div>
        <div class="kpi danger">
          <div class="kpi-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9" /><path d="M13.7 21a2 2 0 0 1-3.4 0" /></svg>
          </div>
          <div><div class="value">{{ data.nb_alertes }}</div><div class="label">Alertes</div></div>
        </div>
      </div>

      <div v-if="data.criticite.raisons.length" class="card" style="padding-top: 14px; padding-bottom: 14px">
        <strong>Facteurs de criticité :</strong>
        <span class="muted"> {{ data.criticite.raisons.join(' · ') }}</span>
      </div>

      <div class="two-col">
        <div class="card">
          <h2>Biens foncier / non foncier</h2>
          <table>
            <tbody>
              <tr>
                <td><span class="badge teal">Bien foncier</span></td>
                <td style="text-align: right"><strong>{{ data.nature['Bien foncier'] }}</strong></td>
              </tr>
              <tr>
                <td><span class="badge gray">Non foncier</span></td>
                <td style="text-align: right"><strong>{{ data.nature['Non foncier'] }}</strong></td>
              </tr>
              <tr>
                <td><span class="badge gold">À déterminer</span></td>
                <td style="text-align: right"><strong>{{ data.nature['À déterminer'] }}</strong></td>
              </tr>
              <tr>
                <td><span class="badge gray">Non renseigné</span></td>
                <td style="text-align: right"><strong>{{ data.nature['Non renseigné'] }}</strong></td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="card">
          <h2>Parcelles par statut juridique</h2>
          <table>
            <tbody>
              <tr v-for="(n, k) in data.par_statut_juridique" :key="k">
                <td>{{ k }}</td>
                <td style="text-align: right"><strong>{{ n }}</strong></td>
              </tr>
              <tr v-if="!Object.keys(data.par_statut_juridique).length"><td class="muted">Aucune parcelle</td></tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h2>Lots ({{ data.nb_lots }})</h2>
        <table>
          <thead>
            <tr><th>Lot</th><th>Libellé</th><th class="num">Sites</th><th class="num">Parcelles</th><th class="num">PAP</th></tr>
          </thead>
          <tbody>
            <tr v-for="l in data.lots" :key="l.id || 'sans-lot'">
              <td><span class="badge" :class="l.id ? 'blue' : 'gray'">{{ l.numero }}</span></td>
              <td>{{ l.libelle || '-' }}</td>
              <td class="num">{{ l.nb_sites }}</td>
              <td class="num">{{ l.nb_parcelles }}</td>
              <td class="num">{{ l.nb_paps }}</td>
            </tr>
            <tr v-if="!data.lots.length"><td colspan="5" class="muted">Aucun lot</td></tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <h2>Sites ({{ data.nb_sites }})</h2>
        <p class="muted" style="margin-top: -8px">Cliquez sur un site pour ouvrir sa fiche détaillée.</p>
        <table>
          <thead>
            <tr>
              <th>Site</th><th>Lot</th><th>Zone</th><th>Enjeu</th>
              <th class="num">Parcelles</th><th class="num">PAP</th><th>Avancement</th><th class="num">Alertes</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="s in data.sites" :key="s.id">
              <td>
                <span v-if="s.code" class="ref" style="margin-right: 6px">{{ s.code }}</span>
                <router-link :to="`/sites/${s.id}`">{{ s.nom }}</router-link>
              </td>
              <td>{{ s.lot }}</td>
              <td>{{ s.zone || '-' }}</td>
              <td>
                <span v-if="s.enjeu_foncier" class="badge" :class="s.enjeu_foncier === 'Élevé' ? 'red' : 'gold'">{{ s.enjeu_foncier }}</span>
                <span v-else class="muted">-</span>
              </td>
              <td class="num">
                <router-link :to="`/parcelles?site_id=${s.id}`">{{ s.nb_parcelles }}</router-link>
              </td>
              <td class="num">{{ s.nb_paps }}</td>
              <td><div class="progress" :title="s.avancement_pct + '%'"><span :style="{ width: s.avancement_pct + '%' }"></span></div></td>
              <td class="num">
                <span v-if="s.nb_alertes" class="badge red">{{ s.nb_alertes }}</span>
                <span v-else class="muted">-</span>
              </td>
            </tr>
            <tr v-if="!data.sites.length"><td colspan="8" class="muted">Aucun site rattaché à ce DAO</td></tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <h2>PAP ({{ data.paps.total }}) — {{ data.paps.payes }} payé(s), {{ data.paps.vulnerables }} vulnérable(s)</h2>
        <div class="muted" style="margin-top: -8px; margin-bottom: 10px">
          Montant total : {{ fmtNum(data.paps.montant_total) }} Ar
        </div>
        <table>
          <thead>
            <tr><th>Code</th><th>Nom</th><th>Parcelle</th><th>Catégorie NES 5</th><th>Vulnérable</th><th>Paiement</th><th class="num">Total (Ar)</th></tr>
          </thead>
          <tbody>
            <tr v-for="a in data.paps.liste" :key="a.id">
              <td><span class="ref">{{ a.code_pap || '-' }}</span></td>
              <td>{{ a.nom }}</td>
              <td>{{ a.parcelle_code || '-' }}</td>
              <td>{{ a.categorie_nes5 || '-' }}</td>
              <td>{{ a.vulnerable || '-' }}</td>
              <td>
                <span v-if="a.paiement_effectif" class="badge green">{{ fmtDate(a.paiement_effectif) }}</span>
                <span v-else class="badge gray">Non payé</span>
              </td>
              <td class="num">{{ fmtNum(a.total) }}</td>
            </tr>
            <tr v-if="!data.paps.liste.length"><td colspan="7" class="muted">Aucun PAP</td></tr>
          </tbody>
        </table>
      </div>
    </template>

    <div v-else-if="!loading && !error" class="card muted">Aucun DAO sélectionné.</div>
  </div>
</template>
