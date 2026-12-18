<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import api from '../api/client'
import { useAuthStore } from '../stores/auth'
import SiteParcelles from '../components/SiteParcelles.vue'

const props = defineProps({ embedded: Boolean })

const auth = useAuthStore()
const sites = ref([])
const regions = ref([])
const districts = ref([])
const communes = ref([])
const allDaos = ref([])
const linkedDaos = ref([])
const selectedDaos = ref([])
const daoSearch = ref('')
const loading = ref(false)
const showForm = ref(false)
const editingId = ref(null)
const formRef = ref(null)
const error = ref('')

const availableDaos = computed(() => {
  const linked = linkedDaos.value.map((d) => d.id)
  const queued = selectedDaos.value.map((d) => d.id)
  const term = daoSearch.value.trim().toLowerCase()
  return allDaos.value.filter(
    (d) =>
      !linked.includes(d.id) &&
      !queued.includes(d.id) &&
      (!term ||
        d.numero.toLowerCase().includes(term) ||
        (d.intitule || '').toLowerCase().includes(term))
  )
})

function queueDao(d) {
  selectedDaos.value.push(d)
  daoSearch.value = ''
}
function unqueueDao(i) {
  selectedDaos.value.splice(i, 1)
}

const filters = reactive({ q: '', region_id: '' })
const ZONES = ['Grand Tanà', 'Ville secondaire']

const empty = {
  code: '', nom: '', zone: '', composante: '', ville_district: '', ouvrage: '', region_id: '', district_id: '', commune_id: '',
  latitude: '', longitude: '', enjeu_foncier: '',
  date_besoin_liberation: '', justification_date_besoin: '', statut_pr: '', date_butoir: '', dup_reference: '', cessibilite_reference: '',
  cae_reference: '', alerte: '', responsable: '',
  nb_parcelles: 0, surface_totale_m2: '', observations: '', observations_blocages: '',
}
const form = reactive({ ...empty })
const ENJEUX = ['Élevé', 'Moyen à élevé', 'Moyen', 'Faible à moyen', 'Faible']

const page = ref(1)
const perPage = 7
const totalPages = computed(() => Math.max(1, Math.ceil(sites.value.length / perPage)))
const paginatedSites = computed(() => sites.value.slice((page.value - 1) * perPage, page.value * perPage))
const rangeStart = computed(() => (sites.value.length ? (page.value - 1) * perPage + 1 : 0))
const rangeEnd = computed(() => Math.min(page.value * perPage, sites.value.length))

watch(totalPages, (t) => {
  if (page.value > t) page.value = t
})

function goPage(p) {
  page.value = Math.min(Math.max(1, p), totalPages.value)
}

async function load() {
  loading.value = true
  try {
    const params = {}
    if (filters.q) params.q = filters.q
    if (filters.region_id) params.region_id = filters.region_id
    const { data } = await api.get('/api/sites', { params })
    sites.value = data
    page.value = 1
  } finally {
    loading.value = false
  }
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

watch(() => form.region_id, (v) => { if (showForm.value) loadDistricts(v) })
watch(() => form.district_id, (v) => { if (showForm.value) loadCommunes(v) })

async function scrollToForm() {
  await nextTick()
  formRef.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function openCreate() {
  Object.assign(form, empty)
  editingId.value = null
  linkedDaos.value = []
  selectedDaos.value = []
  daoSearch.value = ''
  error.value = ''
  showForm.value = true
  scrollToForm()
}

async function openEdit(s) {
  Object.assign(form, empty, {
    code: s.code || '', nom: s.nom, zone: s.zone, composante: s.composante,
    ville_district: s.ville_district,
    ouvrage: s.ouvrage || '',
    region_id: s.region_id || '', district_id: s.district_id || '', commune_id: s.commune_id || '',
    latitude: s.latitude ?? '', longitude: s.longitude ?? '', enjeu_foncier: s.enjeu_foncier || '',
    date_besoin_liberation: s.date_besoin_liberation || '', statut_pr: s.statut_pr || '',
    justification_date_besoin: s.justification_date_besoin || '',
    date_butoir: s.date_butoir || '', dup_reference: s.dup_reference || '',
    cessibilite_reference: s.cessibilite_reference || '', cae_reference: s.cae_reference || '',
    alerte: s.alerte || '', responsable: s.responsable || '',
    nb_parcelles: s.nb_parcelles || 0,
    surface_totale_m2: s.surface_totale_m2 ?? '', observations: s.observations || '',
    observations_blocages: s.observations_blocages || '',
  })
  editingId.value = s.id
  selectedDaos.value = []
  daoSearch.value = ''
  error.value = ''
  showForm.value = true
  scrollToForm()
  await loadDistricts(form.region_id)
  await loadCommunes(form.district_id)
  const { data } = await api.get(`/api/sites/${s.id}`)
  linkedDaos.value = data.daos || []
}

async function detachDao(d) {
  if (!confirm(`Detacher le DAO ${d.numero} de ce site ?`)) return
  await api.delete(`/api/daos/${d.id}/sites/${editingId.value}`)
  const { data } = await api.get(`/api/sites/${editingId.value}`)
  linkedDaos.value = data.daos || []
}

async function save() {
  error.value = ''
  const payload = { ...form }
  Object.keys(payload).forEach((k) => {
    if (payload[k] === '') payload[k] = null
  })
  for (const k of ['region_id', 'district_id', 'commune_id', 'nb_parcelles']) {
    if (payload[k] != null) payload[k] = Number(payload[k])
  }
  for (const k of ['latitude', 'longitude', 'surface_totale_m2']) {
    if (payload[k] != null) payload[k] = Number(payload[k])
  }
  try {
    let siteId = editingId.value
    if (siteId) {
      await api.put(`/api/sites/${siteId}`, payload)
    } else {
      const { data } = await api.post('/api/sites', payload)
      siteId = data.id
    }
    for (const d of selectedDaos.value) {
      try {
        await api.post(`/api/daos/${d.id}/sites`, { site_id: siteId })
      } catch (e) {
        if (e.response?.status !== 409) throw e
      }
    }
    showForm.value = false
    await load()
  } catch (e) {
    error.value = e.response?.data?.detail || 'Erreur lors de l enregistrement'
  }
}

async function remove(s) {
  if (!confirm(`Supprimer le site ${s.nom} ?`)) return
  await api.delete(`/api/sites/${s.id}`)
  await load()
}

onMounted(async () => {
  await loadRegions()
  const { data: daos } = await api.get('/api/daos')
  allDaos.value = daos
  await load()
})
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1 v-if="!embedded">Sites</h1>
        <h2 v-else style="margin: 0">Sites</h2>
        <div class="sub">Sites d'intervention — localisation (commune / district / région)</div>
      </div>
      <button v-if="auth.isEditor" class="btn" @click="openCreate">+ Nouveau site</button>
    </div>

    <div class="card">
      <div class="filters">
        <div class="field" style="flex: 0 0 360px"><label>Recherche</label><input v-model="filters.q" @keyup.enter="load" /></div>
        <div class="field"><label>Region</label>
          <select v-model="filters.region_id" @change="load">
            <option value="">Toutes</option>
            <option v-for="r in regions" :key="r.id" :value="r.id">{{ r.nom }}</option>
          </select>
        </div>
        <button class="btn secondary" @click="load">Filtrer</button>
      </div>

      <table>
        <thead>
          <tr><th>Réf.</th><th>Site</th><th>Zone</th><th>Enjeu</th><th class="num">Parcelles</th><th class="num">PAP</th><th>Avancement</th><th>Alertes</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="s in paginatedSites" :key="s.id">
            <td><span class="ref">{{ s.code || '-' }}</span></td>
            <td><router-link :to="`/sites/${s.id}`">{{ s.nom }}</router-link></td>
            <td>{{ s.zone || '-' }}</td>
            <td>
              <span v-if="s.enjeu_foncier" class="badge" :class="s.enjeu_foncier === 'Élevé' ? 'red' : 'gold'">{{ s.enjeu_foncier }}</span>
              <span v-else class="muted">-</span>
            </td>
            <td class="num"><router-link :to="`/parcelles?site_id=${s.id}`">{{ s.nb_parcelles_reelles ?? 0 }}</router-link></td>
            <td class="num">{{ s.nb_pap ?? 0 }}</td>
            <td>
              <div class="progress" :title="s.avancement_pct + '%'"><span :style="{ width: s.avancement_pct + '%' }"></span></div>
            </td>
            <td><span v-if="s.nb_alertes" class="badge red">{{ s.nb_alertes }}</span><span v-else class="muted">-</span></td>
            <td class="actions-col">
              <div class="row-actions" v-if="auth.isEditor">
                <button class="icon-btn warning" title="Éditer" @click="openEdit(s)">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9" /><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z" /></svg>
                </button>
                <button class="icon-btn danger" title="Supprimer" @click="remove(s)">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" /><path d="M10 11v6M14 11v6" /></svg>
                </button>
              </div>
            </td>
          </tr>
          <tr v-if="!sites.length && !loading"><td colspan="9" class="muted">Aucun site</td></tr>
        </tbody>
      </table>

      <div v-if="sites.length" class="pagination">
        <span class="muted">Affichage {{ rangeStart }}–{{ rangeEnd }} sur {{ sites.length }}</span>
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

    <div v-if="showForm" ref="formRef" class="card">
      <h2>{{ editingId ? 'Modifier' : 'Nouveau' }} site</h2>
      <div v-if="error" class="error">{{ error }}</div>
      <div class="form-grid cols-3">
        <div class="field"><label>Réf. site</label><input v-model="form.code" placeholder="FIA-01 / MJ1-02" /></div>
        <div class="field"><label>Nom *</label><input v-model="form.nom" /></div>
        <div class="field"><label>Zone</label>
          <select v-model="form.zone"><option value="">-</option><option v-for="z in ZONES" :key="z" :value="z">{{ z }}</option></select>
        </div>
        <div class="field"><label>Composante</label><input v-model="form.composante" placeholder="Grandes villes / Villes secondaires" /></div>
        <div class="field"><label>Enjeu foncier</label>
          <select v-model="form.enjeu_foncier"><option value="">-</option><option v-for="e in ENJEUX" :key="e" :value="e">{{ e }}</option></select>
        </div>
        <div class="field"><label>Ville / Localisation</label><input v-model="form.ville_district" /></div>
        <div class="field"><label>Ouvrage(s)</label><input v-model="form.ouvrage" placeholder="Station de traitement, forages..." /></div>
        <div class="field"><label>Region</label>
          <select v-model="form.region_id"><option value="">-</option><option v-for="r in regions" :key="r.id" :value="r.id">{{ r.nom }}</option></select>
        </div>
        <div class="field"><label>District</label>
          <select v-model="form.district_id"><option value="">-</option><option v-for="d in districts" :key="d.id" :value="d.id">{{ d.nom }}</option></select>
        </div>
        <div class="field"><label>Commune</label>
          <select v-model="form.commune_id"><option value="">-</option><option v-for="c in communes" :key="c.id" :value="c.id">{{ c.nom }}</option></select>
        </div>
        <div class="field"><label>Date besoin libération</label><input type="date" v-model="form.date_besoin_liberation" /></div>
        <div class="field"><label>Justification date besoin</label><input v-model="form.justification_date_besoin" /></div>
        <div class="field"><label>Statut PR / PRMS</label><input v-model="form.statut_pr" /></div>
        <div class="field"><label>Date butoir (cut-off)</label><input type="date" v-model="form.date_butoir" /></div>
        <div class="field"><label>DUP (réf. et date)</label><input v-model="form.dup_reference" /></div>
        <div class="field"><label>Arrêté de cessibilité (réf. et date)</label><input v-model="form.cessibilite_reference" /></div>
        <div class="field"><label>CAE (arrêté, date)</label><input v-model="form.cae_reference" /></div>
        <div class="field"><label>Responsable</label><input v-model="form.responsable" /></div>
        <div class="field"><label>Coordonnées GPS</label>
          <div class="gps-pair">
            <input v-model="form.latitude" type="number" step="0.000001" placeholder="Latitude" />
            <input v-model="form.longitude" type="number" step="0.000001" placeholder="Longitude" />
          </div>
        </div>
        <div class="field"><label>Nb parcelles / Surface (m²)</label>
          <div class="gps-pair">
            <input v-model="form.nb_parcelles" type="number" placeholder="Nb parcelles" />
            <input v-model="form.surface_totale_m2" type="number" step="0.01" placeholder="Surface m²" />
          </div>
        </div>
        <div class="field full"><label>Observations</label><textarea v-model="form.observations" rows="2"></textarea></div>
        <div class="field full"><label>Observations / blocages</label><textarea v-model="form.observations_blocages" rows="2"></textarea></div>
      </div>

      <div class="section-sep"></div>
      <h2>DAO liés</h2>
      <p class="muted" style="margin-top: -8px">
        Un site peut dépendre de plusieurs DAO (relation N:N).
      </p>
      <div v-if="editingId && linkedDaos.length" class="link-list">
        <div v-for="d in linkedDaos" :key="d.id" class="link-item">
          <span>{{ d.numero }} <span class="muted">- {{ d.intitule }}</span></span>
          <button v-if="auth.isEditor" class="btn danger small" @click="detachDao(d)">Detacher</button>
        </div>
      </div>
      <div v-else-if="editingId" class="muted" style="margin-bottom: 12px">Aucun DAO lié.</div>

      <div class="field">
        <label>Rattacher des DAO existants</label>
        <div class="picker">
          <div v-if="selectedDaos.length" class="picker-tags">
            <span v-for="(d, i) in selectedDaos" :key="d.id" class="tag">
              {{ d.numero }}
              <button type="button" class="tag-x" @click="unqueueDao(i)" title="Retirer">&times;</button>
            </span>
          </div>
          <input v-model="daoSearch" placeholder="Rechercher un DAO (numéro ou intitulé)..." />
          <div class="picker-list">
            <button
              v-for="d in availableDaos"
              :key="d.id"
              type="button"
              class="picker-item"
              @click="queueDao(d)"
            >
              <span>{{ d.numero }} <span class="muted">— {{ d.intitule }}</span></span>
              <span class="picker-add">+ Ajouter</span>
            </button>
            <div v-if="!availableDaos.length" class="picker-empty muted">Aucun DAO disponible</div>
          </div>
        </div>
      </div>

      <SiteParcelles v-if="editingId" :site-id="Number(editingId)" />

      <div style="margin-top: 14px" class="row-actions">
        <button class="btn success" @click="save">Enregistrer</button>
        <button class="btn secondary" @click="showForm = false">Annuler</button>
      </div>
    </div>
  </div>
</template>
