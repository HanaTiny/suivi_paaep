<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api/client'
import { useAuthStore } from '../stores/auth'
import DaoEtapes from '../components/DaoEtapes.vue'
import SitesView from './SitesView.vue'
import ParcellesView from './ParcellesView.vue'
import PapsView from './PapsView.vue'

const auth = useAuthStore()
const router = useRouter()
const tab = ref('infos')

const daos = ref([])
const allSites = ref([])
const regions = ref([])
const districts = ref([])
const communes = ref([])
const loading = ref(false)
const showForm = ref(false)
const editingId = ref(null)
const error = ref('')

const filters = reactive({ q: '', statut_contrat: '', zone: '' })

const empty = {
  numero: '',
  intitule: '',
  montant_usd: '',
  type_revue: '',
  programme: 'PAAEP',
  zone: '',
  code_step: '',
  date_lancement_prevue: '',
  date_lancement_reelle: '',
  date_remise_offres: '',
  date_signature_contrat: '',
  duree_travaux: '',
  statut_contrat: 'a_lancer',
}
const form = reactive({ ...empty })

const linkedRatt = ref([])
const lots = ref([])
const selectedSites = ref([])
const addSiteId = ref('')
const newSites = ref([])
const showLotModal = ref(false)
const newLot = reactive({ numero: '', libelle: '', ordre: 0 })

const STATUTS = [
  { value: 'a_lancer', label: 'À lancer', badge: 'gray' },
  { value: 'en_cours', label: 'En cours', badge: 'blue' },
  { value: 'signe', label: 'Signé', badge: 'purple' },
  { value: 'termine', label: 'Terminé', badge: 'green' },
  { value: 'annule', label: 'Annulé', badge: 'red' },
  { value: 'offres_remises', label: 'Offre remise', badge: 'orange' },
]
const ZONES = ['Grand Tanà', 'Ville secondaire']
const REVUES = [
  { value: 'a_priori', label: 'À priori' },
  { value: 'a_posteriori', label: 'À posteriori' },
]

const statutLabel = (v) => STATUTS.find((s) => s.value === v)?.label || v || '-'
const statutBadge = (v) => STATUTS.find((s) => s.value === v)?.badge || 'gray'
const zoneBadge = (z) => (z === 'Grand Tanà' ? 'teal' : z === 'Ville secondaire' ? 'blue' : 'gray')

function parseDuree(v) {
  if (v == null || v === '') return null
  const t = String(v).toLowerCase().trim()
  const compact = t.match(/^(\d+(?:[.,]\d+)?)\s*a\s*(\d+(?:[.,]\d+)?)\s*m$/)
  if (compact) return Math.round(parseFloat(compact[1].replace(',', '.')) * 12 + parseFloat(compact[2].replace(',', '.')))
  let total = 0
  let found = false
  let m = t.match(/(\d+(?:[.,]\d+)?)\s*(ans?|années?|annees?|years?|y)\b/)
  if (m) { total += parseFloat(m[1].replace(',', '.')) * 12; found = true }
  m = t.match(/(\d+(?:[.,]\d+)?)\s*(mois|months?|m)\b/)
  if (m) { total += parseFloat(m[1].replace(',', '.')); found = true }
  if (found) return Math.round(total)
  m = t.match(/^(\d+(?:[.,]\d+)?)$/)
  if (m) return Math.round(parseFloat(m[1].replace(',', '.')))
  return null
}
function formatDuree(mois) {
  if (mois == null) return ''
  const a = Math.floor(mois / 12)
  const r = mois % 12
  const parts = []
  if (a) parts.push(`${a} an${a > 1 ? 's' : ''}`)
  if (r || !a) parts.push(`${r} mois`)
  return parts.join(' ')
}
const dureeHint = computed(() => {
  const m = parseDuree(form.duree_travaux)
  return m == null ? '' : `= ${m} mois (${formatDuree(m)})`
})

const hasFilters = computed(() => filters.q || filters.statut_contrat || filters.zone)

const page = ref(1)
const perPage = 6
const totalPages = computed(() => Math.max(1, Math.ceil(daos.value.length / perPage)))
const paginatedDaos = computed(() => daos.value.slice((page.value - 1) * perPage, page.value * perPage))
const rangeStart = computed(() => (daos.value.length ? (page.value - 1) * perPage + 1 : 0))
const rangeEnd = computed(() => Math.min(page.value * perPage, daos.value.length))

watch(totalPages, (t) => {
  if (page.value > t) page.value = t
})

function goPage(p) {
  page.value = Math.min(Math.max(1, p), totalPages.value)
}

const newSiteTemplate = () => ({
  nom: '', zone: '', ville_district: '', ouvrage: '', region_id: '', district_id: '', commune_id: '',
  latitude: '', longitude: '', nb_parcelles: 0, surface_totale_m2: '', lot_id: '',
})

const availableSites = computed(() => {
  const linkedIds = linkedRatt.value.map((r) => r.site_id)
  const queuedIds = selectedSites.value.map((s) => s.id)
  return allSites.value.filter((s) => !linkedIds.includes(s.id) && !queuedIds.includes(s.id))
})

function lotNumero(id) {
  if (!id) return null
  const l = lots.value.find((x) => x.id === Number(id))
  return l ? l.numero : null
}

function sitesForLot(id) {
  return linkedRatt.value.filter((r) => r.lot_id === id)
}
const unassignedSites = computed(() => linkedRatt.value.filter((r) => !r.lot_id))

const siteRows = computed(() => {
  const linked = linkedRatt.value.map((r) => ({ kind: 'linked', key: 'l' + r.id, ...r }))
  const pending = selectedSites.value.map((s, i) => ({
    kind: 'pending', key: 'p' + s.id, idx: i,
    site_id: s.id, site_nom: s.nom, zone: s.zone, ouvrage: s.ouvrage, lot_id: s.lot_id, lot_numero: lotNumero(s.lot_id),
  }))
  const created = newSites.value.map((ns, i) => ({
    kind: 'new', key: 'n' + i, idx: i,
    site_nom: ns.nom, zone: ns.zone, ouvrage: ns.ouvrage, lot_id: ns.lot_id, lot_numero: lotNumero(ns.lot_id),
  }))
  return [...linked, ...pending, ...created]
})

const sitePerPage = 6
const sitePage = ref(1)
const siteTotalPages = computed(() => Math.max(1, Math.ceil(siteRows.value.length / sitePerPage)))
const paginatedSiteRows = computed(() => siteRows.value.slice((sitePage.value - 1) * sitePerPage, sitePage.value * sitePerPage))
const sitesRangeStart = computed(() => (siteRows.value.length ? (sitePage.value - 1) * sitePerPage + 1 : 0))
const sitesRangeEnd = computed(() => Math.min(sitePage.value * sitePerPage, siteRows.value.length))

watch(siteTotalPages, (t) => { if (sitePage.value > t) sitePage.value = t })

function goSitePage(p) {
  sitePage.value = Math.min(Math.max(1, p), siteTotalPages.value)
}

function addExisting() {
  if (!addSiteId.value) return
  const site = allSites.value.find((s) => s.id === Number(addSiteId.value))
  if (!site) return
  selectedSites.value.push({ id: site.id, nom: site.nom, zone: site.zone, ouvrage: site.ouvrage, lot_id: '' })
  addSiteId.value = ''
}

async function setRattLot(row, lotId) {
  error.value = ''
  try {
    await api.put(`/api/daos/${editingId.value}/rattachements/${row.id}`, {
      lot_id: lotId ? Number(lotId) : null,
    })
    await loadRatt(editingId.value)
  } catch (e) {
    error.value = e.response?.data?.detail || 'Erreur lors du rattachement du lot'
  }
}

function onCellLotChange(row, value) {
  if (value === '__new__') {
    openLotModal()
    return
  }
  if (row.kind === 'linked') {
    setRattLot(row, value)
  } else if (row.kind === 'pending') {
    selectedSites.value[row.idx].lot_id = value
  } else if (row.kind === 'new') {
    newSites.value[row.idx].lot_id = value
  }
}

function unqueueSite(i) {
  selectedSites.value.splice(i, 1)
}

function fmtMoney(v) {
  return new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 1 }).format(v || 0) + ' M$'
}

async function load() {
  loading.value = true
  try {
    const params = {}
    if (filters.q) params.q = filters.q
    if (filters.statut_contrat) params.statut_contrat = filters.statut_contrat
    if (filters.zone) params.zone = filters.zone
    const { data } = await api.get('/api/daos', { params })
    daos.value = data
    page.value = 1
  } finally {
    loading.value = false
  }
}

async function loadRefs() {
  const { data } = await api.get('/api/sites')
  allSites.value = data
}

async function loadRegions() {
  const { data } = await api.get('/api/regions')
  regions.value = data
}

async function loadDistricts(regionId) {
  districts.value = []
  communes.value = []
  if (!regionId) return
  const { data } = await api.get('/api/districts', { params: { region_id: regionId } })
  districts.value = data
}

async function loadCommunes(districtId) {
  communes.value = []
  if (!districtId) return
  const { data } = await api.get('/api/communes', { params: { district_id: districtId, limit: 2000 } })
  communes.value = data
}

function resetFilters() {
  filters.q = ''
  filters.statut_contrat = ''
  filters.zone = ''
  load()
}

async function loadRatt(id) {
  const { data } = await api.get(`/api/daos/${id}/rattachements`)
  linkedRatt.value = data
}

async function loadLots(id) {
  const { data } = await api.get(`/api/daos/${id}/lots`)
  lots.value = data
}

async function createLot() {
  error.value = ''
  if (!newLot.numero) { error.value = 'Numero de lot requis'; return }
  try {
    await api.post(`/api/daos/${editingId.value}/lots`, { ...newLot, ordre: Number(newLot.ordre) || 0 })
    Object.assign(newLot, { numero: '', libelle: '', ordre: 0 })
    showLotModal.value = false
    await loadLots(editingId.value)
  } catch (e) {
    error.value = e.response?.data?.detail || 'Erreur lors de la creation du lot'
  }
}

function openLotModal() {
  Object.assign(newLot, { numero: '', libelle: '', ordre: 0 })
  error.value = ''
  showLotModal.value = true
}

async function deleteLot(l) {
  if (!confirm(`Supprimer le lot ${l.numero} ?`)) return
  await api.delete(`/api/daos/${editingId.value}/lots/${l.id}`)
  await Promise.all([loadLots(editingId.value), loadRatt(editingId.value)])
}

function openCreate() {
  Object.assign(form, empty)
  editingId.value = null
  linkedRatt.value = []
  lots.value = []
  selectedSites.value = []
  addSiteId.value = ''
  newSites.value = []
  showLotModal.value = false
  error.value = ''
  showForm.value = true
}

async function openEdit(d) {
  Object.assign(form, empty, d)
  editingId.value = d.id
  selectedSites.value = []
  addSiteId.value = ''
  newSites.value = []
  showLotModal.value = false
  sitePage.value = 1
  error.value = ''
  showForm.value = true
  await Promise.all([loadRatt(d.id), loadLots(d.id)])
}

const showSiteModal = ref(false)
const siteDraft = reactive(newSiteTemplate())

watch(() => siteDraft.region_id, (v) => { if (showSiteModal.value) loadDistricts(v) })
watch(() => siteDraft.district_id, (v) => { if (showSiteModal.value) loadCommunes(v) })

function openSiteModal() {
  Object.assign(siteDraft, newSiteTemplate())
  showSiteModal.value = true
}
function closeSiteModal() {
  showSiteModal.value = false
}
function confirmSiteModal() {
  if (!siteDraft.nom) return
  newSites.value.push({ ...siteDraft })
  showSiteModal.value = false
}
function removeNewSite(i) {
  newSites.value.splice(i, 1)
}

async function save() {
  error.value = ''
  const payload = { ...form }
  Object.keys(payload).forEach((k) => {
    if (payload[k] === '') payload[k] = null
  })
  if (payload.montant_usd != null) payload.montant_usd = Number(payload.montant_usd)
  try {
    let daoId = editingId.value
    if (daoId) {
      await api.put(`/api/daos/${daoId}`, payload)
    } else {
      const { data } = await api.post('/api/daos', payload)
      daoId = data.id
    }

    for (const s of selectedSites.value) {
      try {
        await api.post(`/api/daos/${daoId}/sites`, {
          site_id: s.id,
          lot_id: s.lot_id ? Number(s.lot_id) : null,
        })
      } catch (e) {
        if (e.response?.status !== 409) throw e
      }
    }

    for (const ns of newSites.value) {
      if (!ns.nom) continue
      const sitePayload = {
        nom: ns.nom,
        zone: ns.zone || null,
        ville_district: ns.ville_district || null,
        ouvrage: ns.ouvrage || null,
        region_id: ns.region_id ? Number(ns.region_id) : null,
        district_id: ns.district_id ? Number(ns.district_id) : null,
        commune_id: ns.commune_id ? Number(ns.commune_id) : null,
        latitude: ns.latitude === '' ? null : Number(ns.latitude),
        longitude: ns.longitude === '' ? null : Number(ns.longitude),
        nb_parcelles: ns.nb_parcelles ? Number(ns.nb_parcelles) : 0,
        surface_totale_m2: ns.surface_totale_m2 === '' ? null : Number(ns.surface_totale_m2),
      }
      const { data: created } = await api.post('/api/sites', sitePayload)
      await api.post(`/api/daos/${daoId}/sites`, { site_id: created.id, lot_id: ns.lot_id ? Number(ns.lot_id) : null })
    }

    showForm.value = false
    await Promise.all([load(), loadRefs()])
  } catch (e) {
    error.value = e.response?.data?.detail || 'Erreur lors de l enregistrement'
  }
}

async function detachRatt(r) {
  if (!confirm(`Detacher le site "${r.site_nom}" de ce DAO ?`)) return
  await api.delete(`/api/daos/${editingId.value}/rattachements/${r.id}`)
  await loadRatt(editingId.value)
}

async function remove(d) {
  if (!confirm(`Supprimer le DAO ${d.numero} ?`)) return
  await api.delete(`/api/daos/${d.id}`)
  await load()
}

function goDetail(d) {
  router.push(`/daos/${d.id}`)
}

const importInput = ref(null)
const importResult = ref(null)
const importing = ref(false)
const today = new Date().toLocaleDateString('fr-FR')

async function download(url, filename) {
  const res = await api.get(url, { responseType: 'blob' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob([res.data]))
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(link.href)
}

function doPrint() {
  window.print()
}

function triggerImport() {
  if (importInput.value) importInput.value.click()
}

async function onImportFile(e) {
  const file = e.target.files && e.target.files[0]
  if (!file) return
  importing.value = true
  importResult.value = null
  try {
    const fd = new FormData()
    fd.append('file', file)
    const { data } = await api.post('/api/daos/import', fd)
    importResult.value = data
    await load()
  } catch (err) {
    importResult.value = { error: err.response?.data?.detail || "Erreur lors de l'import" }
  } finally {
    importing.value = false
    e.target.value = ''
  }
}

function cancelImport() {
  importResult.value = null
  if (importInput.value) importInput.value.value = ''
}

const importFoncierInput = ref(null)
function triggerImportFoncier() {
  if (importFoncierInput.value) importFoncierInput.value.click()
}

async function onImportFoncierFiles(e) {
  const files = Array.from(e.target.files || [])
  if (!files.length) return
  importing.value = true
  importResult.value = null
  try {
    const fd = new FormData()
    for (const f of files) fd.append('files', f)
    const { data } = await api.post('/api/imports/foncier', fd)
    importResult.value = {
      created: data.daos,
      sites_created: data.sites,
      parcelles: data.parcelles,
      paps: data.paps,
    }
    await Promise.all([load(), loadRefs()])
  } catch (err) {
    importResult.value = { error: err.response?.data?.detail || "Erreur lors de l'import" }
  } finally {
    importing.value = false
    e.target.value = ''
  }
}

onMounted(async () => {
  await Promise.all([load(), loadRefs(), loadRegions()])
})
</script>

<template>
  <div>
    <div class="print-head" v-if="tab === 'infos'">
      <div>
        <strong>Suivi Foncier PAAEP</strong>
        <span>Liste des DAO - Dossiers d'appel d'offres</span>
      </div>
      <div class="print-meta">Généré le {{ today }}</div>
    </div>

    <div class="page-head no-print">
      <h1 class="inline-title">DAO<span>Dossiers d'appel d'offres</span></h1>
      <button v-if="tab === 'infos' && auth.isEditor" class="btn" @click="openCreate">+ Nouveau DAO</button>
    </div>

    <div class="tabs no-print">
      <button class="tab" :class="{ active: tab === 'infos' }" @click="tab = 'infos'">Informations générales</button>
      <button class="tab" :class="{ active: tab === 'sites' }" @click="tab = 'sites'">Sites</button>
      <button class="tab" :class="{ active: tab === 'parcelles' }" @click="tab = 'parcelles'">Parcelles</button>
      <button class="tab" :class="{ active: tab === 'paps' }" @click="tab = 'paps'">PAP</button>
    </div>

    <template v-if="tab === 'infos'">
    <div class="card">
      <div class="filters no-print">
        <div class="field" style="flex: 0 1 260px">
          <label>Recherche</label>
          <input v-model="filters.q" placeholder="Numéro ou intitulé..." @keyup.enter="load" />
        </div>
        <div class="field">
          <label>Statut</label>
          <select v-model="filters.statut_contrat" @change="load">
            <option value="">Tous</option>
            <option v-for="s in STATUTS" :key="s.value" :value="s.value">{{ s.label }}</option>
          </select>
        </div>
        <div class="field">
          <label>Zone</label>
          <select v-model="filters.zone" @change="load">
            <option value="">Toutes</option>
            <option v-for="z in ZONES" :key="z" :value="z">{{ z }}</option>
          </select>
        </div>
        <button class="btn secondary" @click="load">Filtrer</button>
        <button v-if="hasFilters" class="btn secondary" @click="resetFilters">Réinitialiser</button>

        <div class="filters-right">
          <button class="btn yellow" @click="download('/api/daos/modele.xlsx', 'modele_dao.xlsx')">Modèle</button>
          <button class="btn yellow" @click="download('/api/daos/export.xlsx', 'daos.xlsx')">Export Excel</button>
          <button class="btn yellow" @click="doPrint">Export PDF</button>
          <button class="btn success" @click="triggerImport" :disabled="importing">
            {{ importing ? 'Import en cours...' : 'Importer (modèle)' }}
          </button>
          <button class="btn info" @click="triggerImportFoncier" :disabled="importing">Importer planning / classeurs</button>
          <button v-if="importResult" class="btn secondary" @click="cancelImport">Annuler import</button>
          <input ref="importInput" type="file" accept=".xlsx,.xls" hidden @change="onImportFile" />
          <input ref="importFoncierInput" type="file" accept=".xlsx,.xlsm" multiple hidden @change="onImportFoncierFiles" />
        </div>
      </div>

      <div v-if="importResult" class="import-result no-print" :class="{ error: importResult.error }">
        <template v-if="importResult.error">{{ importResult.error }}</template>
        <template v-else>
          <strong>{{ importResult.created }}</strong> DAO importé(s),
          <strong>{{ importResult.sites_created }}</strong> site(s)<template v-if="importResult.parcelles">,
          <strong>{{ importResult.parcelles }}</strong> parcelle(s), <strong>{{ importResult.paps }}</strong> PAP</template>.
          <span v-if="importResult.errors && importResult.errors.length" class="muted">
            {{ importResult.errors.length }} avertissement(s).
          </span>
        </template>
      </div>

      <table class="table-hover">
        <thead>
          <tr>
            <th>N&deg;</th><th>STEP</th><th>Intitulé</th><th>Zone</th>
            <th class="num">Montant</th><th>Lancement prévu</th><th>Lancement réel</th>
            <th>Remise offres</th><th>Durée</th><th class="num">Sites</th>
            <th>Statut</th><th class="actions-col"></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="d in paginatedDaos" :key="d.id" @click="goDetail(d)" class="clickable">
            <td><span class="ref">{{ d.numero }}</span></td>
            <td class="muted">{{ d.code_step || '-' }}</td>
            <td class="strong"><div class="clamp-2" :title="d.intitule">{{ d.intitule }}</div></td>
            <td><span v-if="d.zone" class="badge" :class="zoneBadge(d.zone)">{{ d.zone }}</span><span v-else class="muted">-</span></td>
            <td class="num strong">{{ d.montant_usd != null ? fmtMoney(d.montant_usd) : '-' }}</td>
            <td>{{ d.date_lancement_prevue || '-' }}</td>
            <td>{{ d.date_lancement_reelle || '-' }}</td>
            <td>{{ d.date_remise_offres || '-' }}</td>
            <td>
              <span v-if="d.duree_travaux">{{ d.duree_travaux }}</span>
              <span v-else class="muted">-</span>
              <span v-if="d.duree_travaux_mois != null" class="muted"> ({{ d.duree_travaux_mois }} mois)</span>
            </td>
            <td class="num"><span class="badge teal">{{ d.nb_sites }}</span></td>
            <td><span class="badge" :class="statutBadge(d.statut_contrat)">{{ statutLabel(d.statut_contrat) }}</span></td>
            <td class="actions-col" @click.stop>
              <div class="row-actions" v-if="auth.isEditor">
                <button class="icon-btn warning" title="Éditer" @click="openEdit(d)">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9" /><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z" /></svg>
                </button>
                <button class="icon-btn danger" title="Supprimer" @click="remove(d)">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" /><path d="M10 11v6M14 11v6" /></svg>
                </button>
              </div>
            </td>
          </tr>
          <tr v-if="!daos.length && !loading">
            <td colspan="12" class="empty-state">Aucun DAO ne correspond aux critères.</td>
          </tr>
        </tbody>
      </table>

      <div v-if="daos.length" class="pagination">
        <span class="muted">Affichage {{ rangeStart }}–{{ rangeEnd }} sur {{ daos.length }}</span>
        <div class="pager">
          <button class="icon-btn" :disabled="page === 1" @click="goPage(page - 1)" title="Précédent">‹</button>
          <button
            v-for="p in totalPages"
            :key="p"
            class="page-btn"
            :class="{ active: p === page }"
            @click="goPage(p)"
          >{{ p }}</button>
          <button class="icon-btn" :disabled="page === totalPages" @click="goPage(page + 1)" title="Suivant">›</button>
        </div>
      </div>
    </div>

    <div v-if="showForm" class="card">
      <h2>{{ editingId ? 'Modifier' : 'Nouveau' }} DAO</h2>
      <div v-if="error" class="error">{{ error }}</div>

      <div class="form-two-col">
        <div class="form-col">
          <h3 class="col-title">Informations du DAO</h3>
          <div class="form-grid">
            <div class="field"><label>Numéro *</label><input v-model="form.numero" placeholder="ex. DAO 16" /></div>
            <div class="field"><label>Statut *</label>
              <select v-model="form.statut_contrat">
                <option v-for="s in STATUTS" :key="s.value" :value="s.value">{{ s.label }}</option>
              </select>
            </div>
            <div class="field"><label>Montant (M$)</label><input v-model="form.montant_usd" type="number" step="0.01" placeholder="ex. 12.5" /></div>
            <div class="field full"><label>Intitulé *</label><textarea v-model="form.intitule" rows="2"></textarea></div>
            <div class="field"><label>Zone</label>
              <select v-model="form.zone"><option value="">-</option><option v-for="z in ZONES" :key="z" :value="z">{{ z }}</option></select>
            </div>
            <div class="field"><label>Type de revue</label>
              <select v-model="form.type_revue">
                <option value="">-</option>
                <option v-for="r in REVUES" :key="r.value" :value="r.value">{{ r.label }}</option>
              </select>
            </div>
            <div class="field"><label>Code STEP</label><input v-model="form.code_step" /></div>
            <div class="field"><label>Lancement prévu</label><input v-model="form.date_lancement_prevue" type="date" /></div>
            <div class="field"><label>Lancement réel</label><input v-model="form.date_lancement_reelle" type="date" /></div>
            <div class="field"><label>Remise des offres</label><input v-model="form.date_remise_offres" type="date" /></div>
            <div class="field"><label>Signature de contrat</label><input v-model="form.date_signature_contrat" type="date" /></div>
            <div class="field">
              <label>Durée des travaux</label>
              <input v-model="form.duree_travaux" placeholder="ex. 2 ans 3 mois / 15 mois / 1 an" />
              <small class="muted">{{ dureeHint || 'Formats : années+mois, mois ou années' }}</small>
              <div class="row-actions" style="margin-top: 4px">
                <button type="button" class="btn secondary small" @click="form.duree_travaux = '12 mois'">12 mois</button>
                <button type="button" class="btn secondary small" @click="form.duree_travaux = '18 mois'">18 mois</button>
                <button type="button" class="btn secondary small" @click="form.duree_travaux = '1 an 6 mois'">1 an 6 mois</button>
                <button type="button" class="btn secondary small" @click="form.duree_travaux = '2 ans'">2 ans</button>
              </div>
            </div>
          </div>
        </div>

        <div class="form-col">
          <h3 class="col-title">Sites rattachés</h3>
          <table class="table-hover">
            <thead>
              <tr><th>Site</th><th>Ouvrage</th><th>Zone</th><th>Lot</th><th class="actions-col"></th></tr>
            </thead>
            <tbody>
              <tr v-if="auth.isEditor" class="add-row">
                <td colspan="5">
                  <div class="add-form">
                    <div class="field" style="flex: 1; min-width: 180px; margin: 0">
                      <label>Site</label>
                      <select v-model="addSiteId">
                        <option value="">- choisir un site -</option>
                        <option v-for="s in availableSites" :key="s.id" :value="s.id">{{ s.nom }}{{ s.zone ? ' — ' + s.zone : '' }}</option>
                      </select>
                    </div>
                    <button type="button" class="icon-btn" title="Ajouter le site" :disabled="!addSiteId" @click="addExisting">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5" /></svg>
                    </button>
                    <button type="button" class="icon-btn" title="Nouveau site" @click="openSiteModal">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14M5 12h14" /></svg>
                    </button>
                  </div>
                </td>
              </tr>
              <tr v-for="row in paginatedSiteRows" :key="row.key">
                <td>
                  <router-link v-if="row.kind === 'linked'" :to="`/sites/${row.site_id}`">{{ row.site_nom }}</router-link>
                  <template v-else>
                    {{ row.site_nom }}
                    <span class="badge" :class="row.kind === 'new' ? 'orange' : 'blue'">{{ row.kind === 'new' ? 'Nouveau' : 'A ajouter' }}</span>
                  </template>
                </td>
                <td>{{ row.ouvrage || '-' }}</td>
                <td>{{ row.zone || '-' }}</td>
                <td>
                  <select :value="row.lot_id || ''" :disabled="!auth.isEditor" @change="onCellLotChange(row, $event.target.value)">
                    <option value="">Aucun lot</option>
                    <option v-for="l in lots" :key="l.id" :value="l.id">{{ l.numero }}</option>
                    <option value="__new__">+ Nouveau lot…</option>
                  </select>
                </td>
                <td class="actions-col">
                  <button v-if="row.kind === 'linked' && auth.isEditor" class="icon-btn danger" title="Détacher" @click="detachRatt(row)">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12" /></svg>
                  </button>
                  <button v-else-if="row.kind === 'pending'" class="icon-btn danger" title="Retirer" @click="unqueueSite(row.idx)">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12" /></svg>
                  </button>
                  <button v-else-if="row.kind === 'new'" class="icon-btn danger" title="Retirer" @click="removeNewSite(row.idx)">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12" /></svg>
                  </button>
                </td>
              </tr>
              <tr v-if="!siteRows.length">
                <td colspan="5" class="muted">
                  <template v-if="editingId">Aucun site rattaché.</template>
                  <template v-else>Enregistrez le DAO pour rattacher des sites.</template>
                </td>
              </tr>
            </tbody>
          </table>

          <div v-if="siteRows.length > sitePerPage" class="pagination no-print">
            <span class="muted">Affichage {{ sitesRangeStart }}–{{ sitesRangeEnd }} sur {{ siteRows.length }}</span>
            <div class="pager">
              <button class="icon-btn" :disabled="sitePage === 1" @click="goSitePage(sitePage - 1)">‹</button>
              <button v-for="p in siteTotalPages" :key="p" class="page-btn" :class="{ active: p === sitePage }" @click="goSitePage(p)">{{ p }}</button>
              <button class="icon-btn" :disabled="sitePage === siteTotalPages" @click="goSitePage(sitePage + 1)">›</button>
            </div>
          </div>

          <details class="lot-manage" style="margin-top: 12px">
            <summary>Gérer les lots ({{ lots.length }})</summary>
            <div class="lot-manage-body">
              <div v-if="!lots.length" class="muted" style="margin-bottom: 8px">Aucun lot.</div>
              <div v-else class="link-list">
                <div v-for="l in lots" :key="l.id" class="link-item">
                  <span><strong>{{ l.numero }}</strong> <span class="muted">- {{ l.libelle || 'sans libellé' }}</span></span>
                  <button v-if="auth.isEditor" class="icon-btn danger" title="Supprimer le lot" @click="deleteLot(l)">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" /><path d="M10 11v6M14 11v6" /></svg>
                  </button>
                </div>
              </div>
              <button v-if="auth.isEditor" class="icon-btn" style="margin-top: 8px" title="Ajouter un lot" @click="openLotModal">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14M5 12h14" /></svg>
              </button>
            </div>
          </details>
        </div>
      </div>

      <DaoEtapes v-if="editingId" :dao-id="editingId" style="margin-top: 20px" />

      <div style="margin-top: 16px" class="row-actions">
        <button class="btn success" @click="save">Enregistrer</button>
        <button class="btn secondary" @click="showForm = false">Annuler</button>
      </div>
    </div>

    <div v-if="showSiteModal" class="modal-overlay" @click.self="closeSiteModal">
      <div class="modal modal-lg">
        <div class="modal-head">
          <h3>Nouveau site</h3>
          <button class="icon-btn" @click="closeSiteModal" title="Fermer">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12" /></svg>
          </button>
        </div>
        <div class="modal-body">
          <div class="form-grid cols-3">
            <div class="field"><label>Nom *</label><input v-model="siteDraft.nom" autofocus /></div>
            <div class="field"><label>Zone</label>
              <select v-model="siteDraft.zone"><option value="">-</option><option v-for="z in ZONES" :key="z" :value="z">{{ z }}</option></select>
            </div>
            <div class="field"><label>Ville / Localisation</label><input v-model="siteDraft.ville_district" /></div>
            <div class="field"><label>Ouvrage(s)</label><input v-model="siteDraft.ouvrage" placeholder="Station de traitement..." /></div>
            <div class="field"><label>Région</label>
              <select v-model="siteDraft.region_id"><option value="">-</option><option v-for="r in regions" :key="r.id" :value="r.id">{{ r.nom }}</option></select>
            </div>
            <div class="field"><label>District</label>
              <select v-model="siteDraft.district_id"><option value="">-</option><option v-for="d in districts" :key="d.id" :value="d.id">{{ d.nom }}</option></select>
            </div>
            <div class="field"><label>Commune</label>
              <select v-model="siteDraft.commune_id"><option value="">-</option><option v-for="c in communes" :key="c.id" :value="c.id">{{ c.nom }}</option></select>
            </div>
            <div class="field"><label>Coordonnées GPS</label>
              <div class="gps-pair">
                <input v-model="siteDraft.latitude" type="number" step="0.000001" placeholder="Latitude" />
                <input v-model="siteDraft.longitude" type="number" step="0.000001" placeholder="Longitude" />
              </div>
            </div>
            <div class="field full"><label>Nb parcelles / Surface (m²)</label>
              <div class="gps-pair">
                <input v-model="siteDraft.nb_parcelles" type="number" placeholder="Nb parcelles" />
                <input v-model="siteDraft.surface_totale_m2" type="number" step="0.01" placeholder="Surface m²" />
              </div>
            </div>
          </div>
        </div>
        <div class="modal-foot">
          <button class="btn success" @click="confirmSiteModal" :disabled="!siteDraft.nom">Ajouter</button>
          <button class="btn secondary" @click="closeSiteModal">Annuler</button>
        </div>
      </div>
    </div>

    <div v-if="showLotModal" class="modal-overlay" @click.self="showLotModal = false">
      <div class="modal">
        <div class="modal-head">
          <h3>Nouveau lot</h3>
          <button class="icon-btn" @click="showLotModal = false" title="Fermer">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12" /></svg>
          </button>
        </div>
        <div class="modal-body">
          <div v-if="error" class="error">{{ error }}</div>
          <div class="form-grid">
            <div class="field"><label>Numéro de lot *</label><input v-model="newLot.numero" placeholder="Lot 1" autofocus /></div>
            <div class="field full"><label>Libellé</label><input v-model="newLot.libelle" /></div>
            <div class="field"><label>Ordre</label><input v-model="newLot.ordre" type="number" /></div>
          </div>
        </div>
        <div class="modal-foot">
          <button class="btn success" :disabled="!newLot.numero" @click="createLot">Enregistrer</button>
          <button class="btn secondary" @click="showLotModal = false">Annuler</button>
        </div>
      </div>
    </div>
    </template>

    <template v-if="tab === 'sites'">
      <SitesView embedded />
    </template>

    <template v-if="tab === 'parcelles'">
      <ParcellesView embedded />
    </template>

    <template v-if="tab === 'paps'">
      <PapsView embedded />
    </template>
  </div>
</template>
