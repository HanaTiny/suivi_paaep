<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '../api/client'
import { useAuthStore } from '../stores/auth'
import DaoEtapes from '../components/DaoEtapes.vue'
import ParcellesView from './ParcellesView.vue'
import PapsView from './PapsView.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const id = route.params.id
const tab = ref('infos')
const dao = ref(null)
const lots = ref([])
const rattachements = ref([])
const allSites = ref([])
const linkSiteId = ref('')
const linkLotId = ref('')
const showLotForm = ref(false)
const newLot = reactive({ numero: '', libelle: '', ordre: 0 })
const error = ref('')

async function load() {
  const [d, l, r] = await Promise.all([
    api.get(`/api/daos/${id}`),
    api.get(`/api/daos/${id}/lots`),
    api.get(`/api/daos/${id}/rattachements`),
  ])
  dao.value = d.data
  lots.value = l.data
  rattachements.value = r.data
}

async function loadAllSites() {
  const { data } = await api.get('/api/sites')
  allSites.value = data
}

async function createLot() {
  error.value = ''
  if (!newLot.numero) { error.value = 'Numero de lot requis'; return }
  try {
    await api.post(`/api/daos/${id}/lots`, { ...newLot, ordre: Number(newLot.ordre) || 0 })
    Object.assign(newLot, { numero: '', libelle: '', ordre: 0 })
    showLotForm.value = false
    await load()
  } catch (e) {
    error.value = e.response?.data?.detail || 'Erreur lors de la creation du lot'
  }
}

async function deleteLot(l) {
  if (!confirm(`Supprimer le lot ${l.numero} ?`)) return
  await api.delete(`/api/daos/${id}/lots/${l.id}`)
  await load()
}

function attachLotToSite(l) {
  linkLotId.value = l.id
}

async function link() {
  error.value = ''
  if (!linkSiteId.value) return
  try {
    await api.post(`/api/daos/${id}/sites`, {
      site_id: Number(linkSiteId.value),
      lot_id: linkLotId.value ? Number(linkLotId.value) : null,
    })
    linkSiteId.value = ''
    linkLotId.value = ''
    await load()
  } catch (e) {
    error.value = e.response?.data?.detail || 'Erreur lors du rattachement'
  }
}

async function unlink(r) {
  if (!confirm(`Detacher ${r.site_nom} de ce DAO ?`)) return
  await api.delete(`/api/daos/${id}/rattachements/${r.id}`)
  await load()
}

function viewSelected() {
  if (linkSiteId.value) router.push(`/sites/${linkSiteId.value}`)
}

onMounted(async () => {
  await load()
  if (auth.isEditor) await loadAllSites()
})
</script>

<template>
  <div v-if="dao">
    <div class="page-head">
      <div>
        <h1>DAO {{ dao.numero }}</h1>
        <div class="sub">{{ dao.intitule }}</div>
      </div>
      <router-link class="btn secondary" to="/daos">Retour</router-link>
    </div>

    <div class="tabs">
      <button class="tab" :class="{ active: tab === 'infos' }" @click="tab = 'infos'">Informations générales</button>
      <button class="tab" :class="{ active: tab === 'sites' }" @click="tab = 'sites'">Sites</button>
      <button class="tab" :class="{ active: tab === 'parcelles' }" @click="tab = 'parcelles'">Parcelles</button>
      <button class="tab" :class="{ active: tab === 'paps' }" @click="tab = 'paps'">PAP</button>
    </div>

    <template v-if="tab === 'infos'">
    <div class="two-col">
      <div class="card">
        <h2>Informations</h2>
        <table>
          <tbody>
            <tr><td class="muted">Montant (M$)</td><td>{{ dao.montant_usd ? Number(dao.montant_usd).toLocaleString('fr-FR') + ' M$' : '-' }}</td></tr>
            <tr><td class="muted">Zone</td><td>{{ dao.zone || '-' }}</td></tr>
            <tr><td class="muted">Programme</td><td>{{ dao.programme || '-' }}</td></tr>
            <tr><td class="muted">Type de revue</td><td>{{ dao.type_revue || '-' }}</td></tr>
            <tr><td class="muted">Statut contrat</td><td><span class="badge blue">{{ dao.statut_contrat || '-' }}</span></td></tr>
            <tr><td class="muted">Lancement prevu</td><td>{{ dao.date_lancement_prevue || '-' }}</td></tr>
            <tr><td class="muted">Lancement reel</td><td>{{ dao.date_lancement_reelle || '-' }}</td></tr>
            <tr><td class="muted">Remise des offres</td><td>{{ dao.date_remise_offres || '-' }}</td></tr>
            <tr><td class="muted">Signature contrat</td><td>{{ dao.date_signature_contrat || '-' }}</td></tr>
            <tr><td class="muted">Duree travaux</td><td>{{ dao.duree_travaux || '-' }}<span v-if="dao.duree_travaux_mois != null" class="muted"> — {{ dao.duree_travaux_mois }} mois</span></td></tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <div class="page-head">
          <h2 style="margin: 0">Lots du DAO ({{ lots.length }})</h2>
          <button v-if="auth.isEditor" class="btn secondary small" @click="showLotForm = !showLotForm">+ Ajouter un lot</button>
        </div>
        <p class="muted" style="margin-top: -6px">Un DAO peut etre divise en plusieurs lots, ou aucun.</p>
        <div v-if="error" class="error">{{ error }}</div>
        <div v-if="showLotForm" class="form-grid" style="margin-bottom: 12px">
          <div class="field"><label>Numero du lot *</label><input v-model="newLot.numero" placeholder="Lot 1" /></div>
          <div class="field"><label>Libelle</label><input v-model="newLot.libelle" /></div>
          <div class="field"><label>Ordre</label><input v-model="newLot.ordre" type="number" /></div>
          <div class="full"><button class="btn success" @click="createLot">Enregistrer</button></div>
        </div>
        <table>
          <thead><tr><th>Lot</th><th>Libelle</th><th></th></tr></thead>
          <tbody>
            <tr v-for="l in lots" :key="l.id">
              <td><span class="ref">{{ l.numero }}</span></td>
              <td>{{ l.libelle || '-' }}</td>
              <td>
                <div class="row-actions" v-if="auth.isEditor">
                  <button class="btn secondary small" @click="attachLotToSite(l)">Rattacher a un site</button>
                  <button class="btn danger small" @click="deleteLot(l)">Suppr.</button>
                </div>
              </td>
            </tr>
            <tr v-if="!lots.length"><td colspan="3" class="muted">Aucun lot (DAO non divise en lots)</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <DaoEtapes :dao-id="Number(id)" />
    </template>

    <template v-if="tab === 'sites'">
    <div class="card">
      <h2>Sites rattaches ({{ rattachements.length }})</h2>
      <table>
        <thead><tr><th>Site</th><th>Zone</th><th>Enjeu foncier</th><th>Lot</th><th></th></tr></thead>
        <tbody>
          <tr v-for="r in rattachements" :key="r.id">
            <td><router-link :to="`/sites/${r.site_id}`">{{ r.site_nom }}</router-link></td>
            <td>{{ r.zone || '-' }}</td>
            <td>{{ r.enjeu_foncier || '-' }}</td>
            <td>
              <span v-if="r.lot_numero" class="badge">{{ r.lot_numero }}<span v-if="r.lot_libelle" class="muted"> — {{ r.lot_libelle }}</span></span>
              <span v-else class="muted">-</span>
            </td>
            <td>
              <div class="row-actions">
                <router-link class="btn secondary small" :to="`/sites/${r.site_id}`">Visualiser</router-link>
                <button v-if="auth.isEditor" class="btn danger small" @click="unlink(r)">Detacher</button>
              </div>
            </td>
          </tr>
          <tr v-if="!rattachements.length"><td colspan="5" class="muted">Aucun site rattache</td></tr>
        </tbody>
      </table>

      <div v-if="auth.isEditor" class="filters" style="margin-top: 14px">
        <div class="field">
          <label>Rattacher un site</label>
          <select v-model="linkSiteId">
            <option value="">- choisir -</option>
            <option v-for="s in allSites" :key="s.id" :value="s.id">{{ s.nom }}</option>
          </select>
        </div>
        <div class="field">
          <label>Lot (optionnel)</label>
          <select v-model="linkLotId">
            <option value="">Aucun lot</option>
            <option v-for="l in lots" :key="l.id" :value="l.id">{{ l.numero }}{{ l.libelle ? ' — ' + l.libelle : '' }}</option>
          </select>
        </div>
        <button class="btn secondary" :disabled="!linkSiteId" @click="viewSelected">Visualiser</button>
        <button class="btn" :disabled="!linkSiteId" @click="link">Rattacher le lot au site</button>
      </div>
    </div>
    </template>

    <template v-if="tab === 'parcelles'">
      <ParcellesView :dao-id="Number(id)" embedded />
    </template>

    <template v-if="tab === 'paps'">
      <PapsView :dao-id="Number(id)" embedded />
    </template>
  </div>
  <div v-else class="muted">Chargement...</div>
</template>
