<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api/client'
import { useAuthStore } from '../stores/auth'
import ParcelleEtapes from '../components/ParcelleEtapes.vue'
import ParcellePaps from '../components/ParcellePaps.vue'

const route = useRoute()
const auth = useAuthStore()
const id = route.params.id

const site = ref(null)
const alertes = ref([])
const parcelles = ref([])
const recensements = ref([])
const plaintes = ref([])
const paps = ref([])
const statutsJuridiques = ref([])
const pRegions = ref([])
const pDistricts = ref([])
const pCommunes = ref([])
const fokontanyOptions = computed(() => [...new Set(parcelles.value.map((p) => p.fokontany).filter(Boolean))].sort())

const allDaos = ref([])
const linkDaoId = ref('')
const linkDaoLotId = ref('')
const linkLots = ref([])
const linkError = ref('')
const availableDaos = computed(() => {
  const linked = (site.value?.daos || []).map((d) => d.id)
  return allDaos.value.filter((d) => !linked.includes(d.id))
})

const regions = ref([])
const districts = ref([])
const communes = ref([])
const editingIdentity = ref(false)
const identityError = ref('')
const ZONES = ['Grand Tanà', 'Ville secondaire']
const ENJEUX = ['Élevé', 'Moyen à élevé', 'Moyen', 'Faible à moyen', 'Faible']
const identity = reactive({
  code: '', nom: '', zone: '', composante: '', ville_district: '', ouvrage: '',
  region_id: '', district_id: '', commune_id: '',
  latitude: '', longitude: '', enjeu_foncier: '',
  date_besoin_liberation: '', statut_pr: '', date_butoir: '',
  justification_date_besoin: '',
  dup_reference: '', cessibilite_reference: '', cae_reference: '',
  alerte: '', responsable: '', surface_totale_m2: '',
  observations: '', observations_blocages: '',
})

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
watch(() => identity.region_id, (v) => { if (editingIdentity.value) loadDistricts(v) })
watch(() => identity.district_id, (v) => { if (editingIdentity.value) loadCommunes(v) })

async function startEditIdentity() {
  Object.assign(identity, {
    code: site.value.code || '', nom: site.value.nom || '', zone: site.value.zone || '',
    composante: site.value.composante || '', ville_district: site.value.ville_district || '',
    ouvrage: site.value.ouvrage || '',
    region_id: site.value.region_id || '', district_id: site.value.district_id || '',
    commune_id: site.value.commune_id || '', latitude: site.value.latitude ?? '',
    longitude: site.value.longitude ?? '', enjeu_foncier: site.value.enjeu_foncier || '',
    date_besoin_liberation: site.value.date_besoin_liberation || '', statut_pr: site.value.statut_pr || '',
    justification_date_besoin: site.value.justification_date_besoin || '',
    date_butoir: site.value.date_butoir || '', dup_reference: site.value.dup_reference || '',
    cessibilite_reference: site.value.cessibilite_reference || '', cae_reference: site.value.cae_reference || '',
    alerte: site.value.alerte || '', responsable: site.value.responsable || '',
    surface_totale_m2: site.value.surface_totale_m2 ?? '',
    observations: site.value.observations || '', observations_blocages: site.value.observations_blocages || '',
  })
  identityError.value = ''
  editingIdentity.value = true
  if (!regions.value.length) await loadRegions()
  await loadDistricts(identity.region_id)
  await loadCommunes(identity.district_id)
}
function cancelEditIdentity() {
  editingIdentity.value = false
  identityError.value = ''
}
async function saveIdentity() {
  identityError.value = ''
  const payload = { ...identity }
  Object.keys(payload).forEach((k) => { if (payload[k] === '') payload[k] = null })
  for (const k of ['region_id', 'district_id', 'commune_id']) if (payload[k] != null) payload[k] = Number(payload[k])
  for (const k of ['latitude', 'longitude', 'surface_totale_m2']) if (payload[k] != null) payload[k] = Number(payload[k])
  try {
    await api.put(`/api/sites/${id}`, payload)
    editingIdentity.value = false
    await load()
  } catch (e) {
    identityError.value = e.response?.data?.detail || "Erreur lors de l'enregistrement"
  }
}

const STATUTS_ETAPE = [
  { value: 'termine', label: 'Terminé' },
  { value: 'en_cours', label: 'En cours' },
  { value: 'bloque', label: 'Bloqué' },
  { value: 'a_verifier', label: 'À vérifier' },
  { value: 'abandonne', label: 'Abandonné' },
  { value: 'a_initier', label: 'À initier' },
]
const STATUTS_REC = ['non_fait', 'partiel', 'complet']
const STATUTS_PLAINTE = ['ouvert', 'en_cours', 'resolue', 'rejetee']

const RISQUES = ['Critique', 'Élevé', 'Moyen à élevé', 'Moyen', 'Faible à moyen', 'Faible']
const CONCORDS = ['Oui', 'Non – succession', 'Non – indivision', 'Non – vente non mutée', 'Propriétaire inconnu', 'À vérifier']

const emptyParcelle = {
  code_parcelle: '', numero_ep: '', reference_titre: '', region: '', district: '', commune: '', fokontany: '', nom_propriete: '',
  statut_juridique: '', nature_bien: '', circuit: '', proprietaire: '', ayant_droit: '',
  date_csj: '', charges_inscriptions: '', concordance_csj: '', anomalie_documentaire: '', reconstitution: '',
  surface_totale_m2: '', superficie_projet_m2: '', surface_emprise_m2: '', pct_emprise: '', type_emprise: '',
  reliquat_viable: '', ouvrage: '', mises_en_valeur: '',
  nb_pap: 0, etape_actuelle: '', pct_avancement: '', date_etape: '', prochaine_action: '',
  responsable: '', echeance: '', liberation_projetee_base: '', liberation_projetee_accel: '',
  date_liberation_effective: '', niveau_risque: '', observations: '',
  statut: '', montant_indemnisation: '', statut_paiement: '', source_file: '', source_statut: '',
  qualite_donnee: 'saisie', dao_id: null,
}
const newParcelle = reactive({ ...emptyParcelle })
const newRec = reactive({ statut_recensement: 'non_fait', statut_bornage: 'non_fait', date_derniere_mission: '', commentaire: '' })
const newPlainte = reactive({ objet: '', plaignant: '', date_depot: '', statut_traitement: 'ouvert' })
const showParcelleForm = ref(false)
const editingParcelleId = ref(null)
const parcelleError = ref('')
const parcellePage = ref(1)
const parcellePerPage = 6
const parcelleTotalPages = computed(() => Math.max(1, Math.ceil(parcelles.value.length / parcellePerPage)))
const paginatedParcelles = computed(() => parcelles.value.slice((parcellePage.value - 1) * parcellePerPage, parcellePage.value * parcellePerPage))
const parcellesRangeStart = computed(() => (parcelles.value.length ? (parcellePage.value - 1) * parcellePerPage + 1 : 0))
const parcellesRangeEnd = computed(() => Math.min(parcellePage.value * parcellePerPage, parcelles.value.length))
const editedParcelle = computed(() => parcelles.value.find((p) => p.id === editingParcelleId.value) || null)
watch(parcelleTotalPages, (t) => { if (parcellePage.value > t) parcellePage.value = t })
function goParcellePage(p) { parcellePage.value = Math.min(Math.max(1, p), parcelleTotalPages.value) }
const showRecForm = ref(false)
const showPlainteForm = ref(false)

const refByStatut = computed(() => Object.fromEntries(statutsJuridiques.value.map((s) => [s.statut, s])))
function applyReferentielParcelle() {
  const ref = refByStatut.value[newParcelle.statut_juridique]
  if (ref) {
    newParcelle.nature_bien = ref.nature_bien
    newParcelle.circuit = ref.circuit
  }
}
function circuitBadge(c) {
  return { EXP: 'red', AFF: 'teal', COL: 'blue', DPU: 'gold', ADET: 'gray' }[c] || 'gray'
}

async function load() {
  const [s, a, p, r, pl, pp, sj] = await Promise.all([
    api.get(`/api/sites/${id}`),
    api.get('/api/alertes', { params: { site_id: id } }),
    api.get('/api/parcelles', { params: { site_id: id } }),
    api.get('/api/recensements', { params: { site_id: id } }),
    api.get('/api/plaintes', { params: { site_id: id } }),
    api.get('/api/paps', { params: { site_id: id } }),
    api.get('/api/ref/statuts-juridiques'),
  ])
  site.value = s.data
  alertes.value = a.data
  parcelles.value = p.data
  recensements.value = r.data
  plaintes.value = pl.data
  paps.value = pp.data
  statutsJuridiques.value = sj.data
}

async function genererEtapes() {
  if (!confirm('Generer / regenerer les etapes a partir du modele de procedure ?')) return
  await api.post(`/api/sites/${id}/generer-etapes`)
  await load()
}

async function saveEtape(e) {
  await api.put(`/api/etapes/${e.id}`, {
    statut: e.statut,
    date_prevue: e.date_prevue || null,
    date_realisation: e.date_realisation || null,
    commentaire: e.commentaire || null,
  })
  await load()
}

async function loadPRegions() {
  if (pRegions.value.length) return
  const { data } = await api.get('/api/regions')
  pRegions.value = data
}
async function loadPDistricts(regionNom) {
  pDistricts.value = []
  pCommunes.value = []
  if (!regionNom) return
  const r = pRegions.value.find((x) => x.nom === regionNom)
  if (!r) return
  const { data } = await api.get('/api/districts', { params: { region_id: r.id } })
  pDistricts.value = data
}
async function loadPCommunes(districtNom) {
  pCommunes.value = []
  if (!districtNom) return
  const d = pDistricts.value.find((x) => x.nom === districtNom)
  if (!d) return
  const { data } = await api.get('/api/communes', { params: { district_id: d.id, limit: 2000 } })
  pCommunes.value = data
}
function onFormRegionChange() {
  newParcelle.district = ''
  newParcelle.commune = ''
  loadPDistricts(newParcelle.region)
}
function onFormDistrictChange() {
  newParcelle.commune = ''
  loadPCommunes(newParcelle.district)
}

function openCreateParcelle() {
  Object.assign(newParcelle, emptyParcelle)
  editingParcelleId.value = null
  parcelleError.value = ''
  pDistricts.value = []
  pCommunes.value = []
  showParcelleForm.value = true
}

async function openEditParcelle(p) {
  const data = { ...emptyParcelle }
  for (const k of Object.keys(emptyParcelle)) {
    if (p[k] !== undefined && p[k] !== null) data[k] = p[k]
  }
  Object.assign(newParcelle, data)
  editingParcelleId.value = p.id
  parcelleError.value = ''
  showParcelleForm.value = true
  await loadPRegions()
  await loadPDistricts(newParcelle.region)
  await loadPCommunes(newParcelle.district)
}

function cancelParcelleForm() {
  showParcelleForm.value = false
  editingParcelleId.value = null
  parcelleError.value = ''
  Object.assign(newParcelle, emptyParcelle)
}

function onParcelleStats(s) {
  newParcelle.etape_actuelle = s.etape_actuelle
  newParcelle.pct_avancement = s.pct_avancement
}

async function saveParcelle() {
  parcelleError.value = ''
  const payload = { ...newParcelle, site_id: Number(id) }
  Object.keys(payload).forEach((k) => { if (payload[k] === '') payload[k] = null })
  for (const k of ['surface_totale_m2', 'superficie_projet_m2', 'surface_emprise_m2', 'pct_emprise', 'montant_indemnisation', 'pct_avancement', 'nb_pap']) {
    if (payload[k] != null) payload[k] = Number(payload[k])
  }
  if (payload.dao_id != null) payload.dao_id = Number(payload.dao_id)
  try {
    if (editingParcelleId.value) await api.put(`/api/parcelles/${editingParcelleId.value}`, payload)
    else await api.post('/api/parcelles', payload)
    cancelParcelleForm()
    await load()
  } catch (e) {
    parcelleError.value = e.response?.data?.detail || "Erreur lors de l'enregistrement"
  }
}

async function delParcelle(p) {
  if (!confirm('Supprimer cette parcelle ?')) return
  await api.delete(`/api/parcelles/${p.id}`)
  await load()
}

async function addRec() {
  await api.post('/api/recensements', { ...newRec, site_id: Number(id) })
  Object.assign(newRec, { statut_recensement: 'non_fait', statut_bornage: 'non_fait', date_derniere_mission: '', commentaire: '' })
  showRecForm.value = false
  await load()
}

async function addPlainte() {
  await api.post('/api/plaintes', { ...newPlainte, site_id: Number(id) })
  Object.assign(newPlainte, { objet: '', plaignant: '', date_depot: '', statut_traitement: 'ouvert' })
  showPlainteForm.value = false
  await load()
}

function alerteBadge(e) {
  const map = { RETARD: 'red', ECHEANCE_PROCHE: 'orange', SANS_MAJ: 'gray' }
  return map[e.type_alerte] || 'gray'
}

async function loadAllDaos() {
  const { data } = await api.get('/api/daos')
  allDaos.value = data
}
async function loadLinkLots(daoId) {
  linkLots.value = []
  if (!daoId) return
  const { data } = await api.get(`/api/daos/${daoId}/lots`)
  linkLots.value = data
}
watch(() => linkDaoId, (v) => { linkDaoLotId.value = ''; loadLinkLots(v) })
async function linkDao() {
  linkError.value = ''
  if (!linkDaoId.value) return
  try {
    await api.post(`/api/daos/${linkDaoId.value}/sites`, {
      site_id: Number(id),
      lot_id: linkDaoLotId.value ? Number(linkDaoLotId.value) : null,
    })
    linkDaoId.value = ''
    linkDaoLotId.value = ''
    await load()
  } catch (e) {
    linkError.value = e.response?.data?.detail || 'Erreur lors du rattachement'
  }
}
async function detachDao(d) {
  if (!confirm(`Détacher le DAO ${d.numero} de ce site ?`)) return
  await api.delete(`/api/sites/${id}/daos/${d.id}`)
  await load()
}

onMounted(async () => { await load(); await loadPRegions(); if (auth.isEditor) await loadAllDaos() })
</script>

<template>
  <div v-if="site">
    <div class="page-head">
      <div>
        <h1>{{ site.nom }}</h1>
        <div class="sub">
          <span v-if="site.code" class="badge gray" style="margin-right: 8px">{{ site.code }}</span>
          {{ site.zone || '-' }} - {{ site.ville_district || '-' }}
          <span v-if="site.enjeu_foncier" class="badge orange" style="margin-left: 8px">Enjeu {{ site.enjeu_foncier }}</span>
        </div>
      </div>
      <div class="row-actions">
        <router-link class="btn" :to="`/sites/${id}/fiche`">Fiche technique</router-link>
        <router-link class="btn secondary" to="/sites">Retour</router-link>
      </div>
    </div>

    <div class="kpi-grid">
      <div class="kpi"><div class="value">{{ site.avancement_pct }}%</div><div class="label">Avancement</div></div>
      <div class="kpi"><div class="value">{{ site.etapes.length }}</div><div class="label">Etapes</div></div>
      <div class="kpi"><div class="value">{{ parcelles.length }}</div><div class="label">Parcelles / PAP</div></div>
      <div class="kpi danger"><div class="value">{{ alertes.length }}</div><div class="label">Alertes</div></div>
    </div>

    <div class="two-col col-60-40">
      <div class="card">
        <div class="page-head">
          <h2 style="margin: 0">Identite du site</h2>
          <button v-if="auth.isEditor && !editingIdentity" class="btn secondary small" @click="startEditIdentity">Modifier</button>
        </div>
        <div v-if="identityError" class="error">{{ identityError }}</div>

        <div v-if="editingIdentity" class="form-grid">
          <div class="form-section">Identification</div>
          <div class="field"><label>Réf. site</label><input v-model="identity.code" /></div>
          <div class="field"><label>Nom *</label><input v-model="identity.nom" /></div>
          <div class="field"><label>Zone</label>
            <select v-model="identity.zone"><option value="">-</option><option v-for="z in ZONES" :key="z" :value="z">{{ z }}</option></select>
          </div>
          <div class="field"><label>Composante</label><input v-model="identity.composante" placeholder="Grandes villes / Villes secondaires" /></div>
          <div class="field"><label>Ouvrage(s)</label><input v-model="identity.ouvrage" placeholder="Station de traitement, forages..." /></div>
          <div class="field"><label>Enjeu foncier</label>
            <select v-model="identity.enjeu_foncier"><option value="">-</option><option v-for="e in ENJEUX" :key="e" :value="e">{{ e }}</option></select>
          </div>

          <div class="form-section">Localisation</div>
          <div class="field"><label>Ville / Localisation</label><input v-model="identity.ville_district" /></div>
          <div class="field"><label>Region</label>
            <select v-model="identity.region_id"><option value="">-</option><option v-for="r in regions" :key="r.id" :value="r.id">{{ r.nom }}</option></select>
          </div>
          <div class="field"><label>District</label>
            <select v-model="identity.district_id"><option value="">-</option><option v-for="d in districts" :key="d.id" :value="d.id">{{ d.nom }}</option></select>
          </div>
          <div class="field"><label>Commune</label>
            <select v-model="identity.commune_id"><option value="">-</option><option v-for="c in communes" :key="c.id" :value="c.id">{{ c.nom }}</option></select>
          </div>

          <div class="form-section">Coordonnées</div>
          <div class="field"><label>GPS (latitude, longitude)</label>
            <div class="gps-pair">
              <input v-model="identity.latitude" type="number" step="0.000001" placeholder="Latitude" />
              <input v-model="identity.longitude" type="number" step="0.000001" placeholder="Longitude" />
            </div>
          </div>

          <div class="form-section">Calendrier et actes collectifs</div>
          <div class="field"><label>Date besoin libération</label><input type="date" v-model="identity.date_besoin_liberation" /></div>
          <div class="field full"><label>Justification date besoin</label><input v-model="identity.justification_date_besoin" /></div>
          <div class="field"><label>Statut PR / PRMS</label><input v-model="identity.statut_pr" /></div>
          <div class="field"><label>Date butoir (cut-off)</label><input type="date" v-model="identity.date_butoir" /></div>
          <div class="field"><label>DUP (réf. et date)</label><input v-model="identity.dup_reference" /></div>
          <div class="field"><label>Arrêté de cessibilité (réf. et date)</label><input v-model="identity.cessibilite_reference" /></div>
          <div class="field"><label>CAE (arrêté, date de descente)</label><input v-model="identity.cae_reference" /></div>

          <div class="form-section">Pilotage</div>
          <div class="field"><label>Responsable</label><input v-model="identity.responsable" /></div>
          <div class="field"><label>Surface totale (m²)</label><input type="number" step="0.01" v-model="identity.surface_totale_m2" /></div>
          <div class="field full"><label>Observations</label><textarea rows="2" v-model="identity.observations"></textarea></div>
          <div class="field full"><label>Observations / blocages</label><textarea rows="2" v-model="identity.observations_blocages"></textarea></div>
          <div class="full row-actions">
            <button class="btn success" @click="saveIdentity">Enregistrer</button>
            <button class="btn secondary" @click="cancelEditIdentity">Annuler</button>
          </div>
        </div>

        <table v-else>
          <tbody>
            <tr><td class="muted">Code</td><td>{{ site.code || '-' }}</td></tr>
            <tr><td class="muted">Zone / Composante</td><td>{{ site.zone || '-' }}{{ site.composante ? ' -- ' + site.composante : '' }}</td></tr>
            <tr><td class="muted">Ville / District</td><td>{{ site.ville_district || '-' }}</td></tr>
            <tr><td class="muted">Ouvrage(s)</td><td>{{ site.ouvrage || '-' }}</td></tr>
            <tr><td class="muted">Region</td><td>{{ site.region_nom || '-' }}</td></tr>
            <tr><td class="muted">District</td><td>{{ site.district_nom || '-' }}</td></tr>
            <tr><td class="muted">Commune</td><td>{{ site.commune_nom || '-' }}</td></tr>
            <tr><td class="muted">GPS</td><td>{{ site.latitude ?? '-' }}, {{ site.longitude ?? '-' }}</td></tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <h2>DAO ({{ site.daos.length }})</h2>
        <div style="max-height: 240px; overflow: auto">
        <table>
          <thead><tr><th>N&deg;</th><th>Intitule</th><th>Statut</th><th class="num">Montant (M$)</th><th class="actions-col"></th></tr></thead>
          <tbody>
            <tr v-for="d in site.daos" :key="d.id">
              <td><router-link :to="`/daos/${d.id}`">{{ d.numero }}</router-link></td>
              <td>{{ d.intitule }}</td>
              <td>{{ d.statut_contrat || '-' }}</td>
              <td class="num">{{ d.montant_usd != null ? Number(d.montant_usd).toLocaleString('fr-FR') : '-' }}</td>
              <td class="actions-col">
                <button v-if="auth.isEditor" class="icon-btn danger" title="Détacher" @click="detachDao(d)">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12" /></svg>
                </button>
              </td>
            </tr>
            <tr v-if="!site.daos.length"><td colspan="5" class="muted">Aucun DAO</td></tr>
          </tbody>
        </table>
        </div>

        <div v-if="auth.isEditor" class="add-form" style="margin-top: 10px">
          <select v-model="linkDaoId" style="flex: 1; min-width: 0">
            <option value="">+ Rattacher un DAO…</option>
            <option v-for="d in availableDaos" :key="d.id" :value="d.id">{{ d.numero }} — {{ d.intitule }}</option>
          </select>
          <select v-model="linkDaoLotId" style="flex: 0 0 120px">
            <option value="">Lot</option>
            <option v-for="l in linkLots" :key="l.id" :value="l.id">{{ l.numero }}</option>
          </select>
          <button class="icon-btn success" title="Rattacher" :disabled="!linkDaoId" @click="linkDao">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5" /></svg>
          </button>
        </div>
        <div v-if="linkError" class="error" style="margin-top: 8px">{{ linkError }}</div>
      </div>
    </div>

    <div class="card">
      <div class="page-head">
        <h2 style="margin: 0">Parcelles</h2>
        <button v-if="auth.isEditor" class="btn secondary small" @click="openCreateParcelle">+ Ajouter parcelle</button>
      </div>
      <div v-if="showParcelleForm" class="form-grid" style="margin-bottom: 12px">
        <div v-if="parcelleError" class="error full">{{ parcelleError }}</div>
        <div class="form-section">{{ editingParcelleId ? 'Modifier' : 'Nouvelle' }} parcelle</div>

        <div class="form-section">Identification</div>
        <div class="field"><label>ID parcelle</label><input v-model="newParcelle.code_parcelle" placeholder="F-..." :disabled="!!editingParcelleId" /></div>
        <div class="field"><label>DAO (auto)</label>
          <select v-model="newParcelle.dao_id">
            <option :value="null">-</option>
            <option v-for="d in site.daos" :key="d.id" :value="d.id">{{ d.numero }}</option>
          </select>
        </div>
        <div class="field"><label>EP n&deg;</label><input v-model="newParcelle.numero_ep" /></div>
        <div class="field-row field-row-2">
          <div class="field"><label>Référence foncière</label><input v-model="newParcelle.reference_titre" /></div>
          <div class="field"><label>Nom de la propriété</label><input v-model="newParcelle.nom_propriete" /></div>
        </div>
        <div class="field-row field-row-4">
          <div class="field"><label>Région</label>
            <select v-model="newParcelle.region" @change="onFormRegionChange">
              <option value="">-</option>
              <option v-for="r in pRegions" :key="r.id" :value="r.nom">{{ r.nom }}</option>
            </select>
          </div>
          <div class="field"><label>District</label>
            <select v-model="newParcelle.district" @change="onFormDistrictChange">
              <option value="">-</option>
              <option v-for="d in pDistricts" :key="d.id" :value="d.nom">{{ d.nom }}</option>
            </select>
          </div>
          <div class="field"><label>Commune</label>
            <select v-model="newParcelle.commune">
              <option value="">-</option>
              <option v-for="c in pCommunes" :key="c.id" :value="c.nom">{{ c.nom }}</option>
            </select>
          </div>
          <div class="field"><label>Fokontany</label>
            <input v-model="newParcelle.fokontany" list="parcelle-fokontany" />
            <datalist id="parcelle-fokontany"><option v-for="f in fokontanyOptions" :key="f" :value="f" /></datalist>
          </div>
        </div>

        <div class="form-section">Situation juridique</div>
        <div class="field"><label>Statut juridique</label>
          <select v-model="newParcelle.statut_juridique" @change="applyReferentielParcelle">
            <option value="">-</option>
            <option v-for="r in statutsJuridiques" :key="r.id" :value="r.statut">{{ r.statut }}</option>
          </select>
        </div>
        <div class="field"><label>Nature du bien (auto)</label><input :value="newParcelle.nature_bien" readonly /></div>
        <div class="field"><label>Circuit (auto)</label><input :value="newParcelle.circuit" readonly /></div>
        <div class="field"><label>Propriétaire(s) inscrit(s) au CSJ</label><input v-model="newParcelle.proprietaire" /></div>
        <div class="field"><label>Date du CSJ</label><input type="date" v-model="newParcelle.date_csj" /></div>
        <div class="field full"><label>Charges et inscriptions (hypothèque, bail, opposition)</label><input v-model="newParcelle.charges_inscriptions" /></div>
        <div class="field"><label>Concordance CSJ / occupant réel</label>
          <select v-model="newParcelle.concordance_csj"><option value="">-</option><option v-for="c in CONCORDS" :key="c" :value="c">{{ c }}</option></select>
        </div>
        <div class="form-section">Superficies et biens</div>
        <div class="field"><label>Superficie totale propriété (m²)</label><input type="number" step="0.01" v-model="newParcelle.surface_totale_m2" /></div>
        <div class="field"><label>Superficie projet (m²)</label><input type="number" step="0.01" v-model="newParcelle.superficie_projet_m2" /></div>
        <div class="field"><label>Reliquat viable ?</label><input v-model="newParcelle.reliquat_viable" /></div>
        <div class="field full"><label>Ouvrage / consistance</label><textarea rows="2" v-model="newParcelle.ouvrage"></textarea></div>
        <div class="field full"><label>Mises en valeur sur l'emprise (bâti, cultures, arbres…)</label><textarea rows="2" v-model="newParcelle.mises_en_valeur"></textarea></div>

        <div class="form-section">Procédure</div>
        <div class="field"><label>Nb PAP (auto)</label><input type="number" v-model="newParcelle.nb_pap" disabled /></div>
        <div class="field span-2"><label>Étape actuelle</label><input v-model="newParcelle.etape_actuelle" disabled /></div>
        <div class="field"><label>% avancement (auto)</label>
          <div class="progress" :title="(newParcelle.pct_avancement || 0) + '%'"><span :style="{ width: Math.min(100, Number(newParcelle.pct_avancement) || 0) + '%' }"></span></div>
          <small class="muted">{{ newParcelle.pct_avancement || 0 }} %</small>
        </div>
        <div class="field"><label>Date de l'étape</label><input type="date" v-model="newParcelle.date_etape" /></div>
        <div class="field full"><label>Prochaine action</label><input v-model="newParcelle.prochaine_action" /></div>
        <div class="field"><label>Responsable</label><input v-model="newParcelle.responsable" /></div>
        <div class="field"><label>Échéance</label><input type="date" v-model="newParcelle.echeance" /></div>
        <div class="field"><label>Date libération effective</label><input type="date" v-model="newParcelle.date_liberation_effective" /></div>

        <div class="form-section">Pilotage</div>
        <div class="field"><label>Niveau de risque</label>
          <select v-model="newParcelle.niveau_risque"><option value="">-</option><option v-for="r in RISQUES" :key="r" :value="r">{{ r }}</option></select>
        </div>
        <div class="field full"><label>Observations / blocages</label><textarea rows="2" v-model="newParcelle.observations"></textarea></div>
        <div class="field"><label>Statut connu à la reprise (source)</label><input v-model="newParcelle.source_statut" /></div>
        <div class="field"><label>Montant indemnisation</label><input type="number" v-model="newParcelle.montant_indemnisation" /></div>
        <div class="field"><label>Qualité donnée</label>
          <select v-model="newParcelle.qualite_donnee">
            <option value="saisie">saisie</option>
            <option value="verifiee">verifiee</option>
            <option value="estimee">estimee</option>
          </select>
        </div>

        <ParcelleEtapes v-if="editingParcelleId && newParcelle.circuit" :parcelle-id="Number(editingParcelleId)" :circuit="newParcelle.circuit" @stats="onParcelleStats" />
        <ParcellePaps v-if="editingParcelleId" :parcelle-id="Number(editingParcelleId)" :parcelle="editedParcelle" />

        <div class="full row-actions">
          <button class="btn success" @click="saveParcelle">Enregistrer</button>
          <button class="btn secondary" @click="cancelParcelleForm">Annuler</button>
        </div>
      </div>
      <table>
        <thead><tr><th>Réf.</th><th>EP</th><th>Propriétaire</th><th>DAO</th><th>Statut juridique</th><th>Circuit</th><th>Étape</th><th class="num">Projet m2</th><th>Libération</th><th class="actions-col"></th></tr></thead>
        <tbody>
          <tr v-for="p in paginatedParcelles" :key="p.id">
            <td><span class="ref">{{ p.code_parcelle || '-' }}</span></td>
            <td>{{ p.numero_ep || '-' }}</td>
            <td>{{ p.proprietaire || '-' }}</td>
            <td>
              <router-link v-if="p.dao_id" :to="`/daos/${p.dao_id}`">{{ p.dao_numero || p.dao_id }}</router-link>
              <span v-else class="muted">-</span>
            </td>
            <td>{{ p.statut_juridique || '-' }}</td>
            <td><span v-if="p.circuit" class="badge" :class="circuitBadge(p.circuit)">{{ p.circuit }}</span><span v-else class="muted">-</span></td>
            <td class="muted">{{ p.etape_actuelle || '-' }}</td>
            <td class="num">{{ p.superficie_projet_m2 ?? p.surface_emprise_m2 ?? '-' }}</td>
            <td>{{ p.date_liberation_effective || '-' }}</td>
            <td class="actions-col">
              <div class="row-actions" v-if="auth.isEditor">
                <button class="icon-btn warning" title="Modifier" @click="openEditParcelle(p)">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9" /><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z" /></svg>
                </button>
                <button class="icon-btn danger" title="Supprimer" @click="delParcelle(p)">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" /><path d="M10 11v6M14 11v6" /></svg>
                </button>
              </div>
            </td>
          </tr>
          <tr v-if="!parcelles.length"><td colspan="10" class="muted">Aucune parcelle</td></tr>
        </tbody>
      </table>
      <div v-if="parcelles.length > parcellePerPage" class="pagination no-print">
        <span class="muted">Affichage {{ parcellesRangeStart }}–{{ parcellesRangeEnd }} sur {{ parcelles.length }}</span>
        <div class="pager">
          <button class="icon-btn" :disabled="parcellePage === 1" @click="goParcellePage(parcellePage - 1)">‹</button>
          <button v-for="p in parcelleTotalPages" :key="p" class="page-btn" :class="{ active: p === parcellePage }" @click="goParcellePage(p)">{{ p }}</button>
          <button class="icon-btn" :disabled="parcellePage === parcelleTotalPages" @click="goParcellePage(parcellePage + 1)">›</button>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="page-head">
        <h2 style="margin: 0">Suivi des étapes hors règle statut</h2>
      </div>
      <table>
        <thead>
          <tr><th>#</th><th>Etape</th><th>Statut</th><th>Date début</th><th>Date fin</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="e in site.etapes" :key="e.id">
            <td>{{ e.ordre }}</td>
            <td>{{ e.libelle }}</td>
            <td>
              <select v-model="e.statut" :disabled="!auth.isEditor">
                <option v-for="s in STATUTS_ETAPE" :key="s.value" :value="s.value">{{ s.label }}</option>
              </select>
            </td>
            <td><input type="date" v-model="e.date_prevue" :disabled="!auth.isEditor" /></td>
            <td><input type="date" v-model="e.date_realisation" :disabled="!auth.isEditor" /></td>
            <td><button v-if="auth.isEditor" class="btn success small" @click="saveEtape(e)">Enreg.</button></td>
          </tr>
          <tr v-if="!site.etapes.length"><td colspan="6" class="muted">Aucune etape.</td></tr>
        </tbody>
      </table>
    </div>

    <div class="card">
      <div class="page-head">
          <h2 style="margin: 0">PAP ({{ paps.length }})</h2>
          <router-link class="btn secondary small" to="/paps">Gérer les PAP</router-link>
        </div>
        <table>
          <thead><tr><th>Réf.</th><th>Nom / raison sociale</th><th>Parcelle</th><th>Qualité</th><th>Vulnérable</th><th class="num">Total</th><th>Paiement</th></tr></thead>
          <tbody>
            <tr v-for="p in paps" :key="p.id">
              <td><span class="ref">{{ p.code_pap || '-' }}</span></td>
              <td>{{ p.nom }}</td>
              <td>{{ p.parcelle_code || '-' }}</td>
              <td>{{ p.qualite || '-' }}</td>
              <td>{{ p.vulnerable || '-' }}</td>
              <td class="num">{{ p.total != null ? new Intl.NumberFormat('fr-FR').format(p.total) : '-' }}</td>
              <td>{{ p.paiement_effectif || '-' }}</td>
            </tr>
            <tr v-if="!paps.length"><td colspan="7" class="muted">Aucune PAP</td></tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <div class="page-head">
          <h2 style="margin: 0">Recensement / CEL</h2>
          <button v-if="auth.isEditor" class="btn secondary small" @click="showRecForm = !showRecForm">+ Ajouter</button>
        </div>
        <div v-if="showRecForm" class="form-grid" style="margin-bottom: 12px">
          <div class="field"><label>Recensement</label>
            <select v-model="newRec.statut_recensement"><option v-for="s in STATUTS_REC" :key="s" :value="s">{{ s }}</option></select>
          </div>
          <div class="field"><label>Bornage</label>
            <select v-model="newRec.statut_bornage"><option v-for="s in STATUTS_REC" :key="s" :value="s">{{ s }}</option></select>
          </div>
          <div class="field"><label>Derniere mission</label><input type="date" v-model="newRec.date_derniere_mission" /></div>
          <div class="full"><button class="btn success" @click="addRec">Enregistrer</button></div>
        </div>
        <table>
          <thead><tr><th>Recensement</th><th>Bornage</th><th>Mission</th></tr></thead>
          <tbody>
            <tr v-for="r in recensements" :key="r.id">
              <td>{{ r.statut_recensement }}</td>
              <td>{{ r.statut_bornage }}</td>
              <td>{{ r.date_derniere_mission }}</td>
            </tr>
            <tr v-if="!recensements.length"><td colspan="3" class="muted">Aucun recensement</td></tr>
          </tbody>
        </table>

        <div class="page-head" style="margin-top: 16px">
          <h2 style="margin: 0">Plaintes / MGP</h2>
          <button v-if="auth.isEditor" class="btn secondary small" @click="showPlainteForm = !showPlainteForm">+ Ajouter</button>
        </div>
        <div v-if="showPlainteForm" class="form-grid" style="margin-bottom: 12px">
          <div class="field full"><label>Objet</label><input v-model="newPlainte.objet" /></div>
          <div class="field"><label>Plaignant</label><input v-model="newPlainte.plaignant" /></div>
          <div class="field"><label>Date depot</label><input type="date" v-model="newPlainte.date_depot" /></div>
          <div class="field"><label>Statut</label>
            <select v-model="newPlainte.statut_traitement"><option v-for="s in STATUTS_PLAINTE" :key="s" :value="s">{{ s }}</option></select>
          </div>
          <div class="full"><button class="btn success" @click="addPlainte">Enregistrer</button></div>
        </div>
        <table>
          <thead><tr><th>Objet</th><th>Statut</th><th>Date</th></tr></thead>
          <tbody>
            <tr v-for="p in plaintes" :key="p.id">
              <td>{{ p.objet }}</td>
              <td>{{ p.statut_traitement }}</td>
              <td>{{ p.date_depot }}</td>
            </tr>
            <tr v-if="!plaintes.length"><td colspan="3" class="muted">Aucune plainte</td></tr>
          </tbody>
        </table>
      </div>

    <div class="card">
      <h2>Alertes du site</h2>
      <table>
        <thead><tr><th>Etape</th><th>Type</th><th>Date prevue</th><th>Statut</th></tr></thead>
        <tbody>
          <tr v-for="a in alertes" :key="a.etape_id">
            <td>{{ a.etape }}</td>
            <td><span class="badge" :class="alerteBadge(a)">{{ a.type_alerte }}</span></td>
            <td>{{ a.date_prevue }}</td>
            <td>{{ a.statut }}</td>
          </tr>
          <tr v-if="!alertes.length"><td colspan="4" class="muted">Aucune alerte</td></tr>
        </tbody>
      </table>
    </div>
  </div>
  <div v-else class="muted">Chargement...</div>
</template>
