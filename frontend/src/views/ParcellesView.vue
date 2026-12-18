<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api/client'
import { useAuthStore } from '../stores/auth'
import ParcelleEtapes from '../components/ParcelleEtapes.vue'
import ParcellePaps from '../components/ParcellePaps.vue'

const props = defineProps({
  daoId: { type: Number, default: null },
  embedded: Boolean,
})

const auth = useAuthStore()
const route = useRoute()

const parcelles = ref([])
const sites = ref([])
const daos = ref([])
const statuts = ref([])
const circuits = ref([])
const pRegions = ref([])
const pDistricts = ref([])
const pCommunes = ref([])
const fokontanyOptions = computed(() => [...new Set(parcelles.value.map((p) => p.fokontany).filter(Boolean))].sort())
const loading = ref(false)
const showForm = ref(false)
const editingId = ref(null)
const error = ref('')

const filters = reactive({ q: '', site_id: route.query.site_id || '', dao_id: props.daoId ? String(props.daoId) : '', statut_juridique: '', circuit: '', niveau_risque: '' })

const RISQUES = ['Critique', 'Élevé', 'Moyen à élevé', 'Moyen', 'Faible à moyen', 'Faible']
const CONCORDS = ['Oui', 'Non – succession', 'Non – indivision', 'Non – vente non mutée', 'Propriétaire inconnu', 'À vérifier']

const empty = {
  code_parcelle: '', site_id: '', dao_id: '', numero_ep: '', reference_titre: '', region: '', district: '', commune: '', fokontany: '',
  nom_propriete: '', proprietaire: '', statut_juridique: '', nature_bien: '', circuit: '',
  date_csj: '', charges_inscriptions: '', concordance_csj: '', anomalie_documentaire: '', reconstitution: '',
  surface_totale_m2: '', superficie_projet_m2: '', pct_emprise: '', type_emprise: '', reliquat_viable: '',
  ouvrage: '', mises_en_valeur: '', nb_pap: '', etape_actuelle: '', pct_avancement: '', date_etape: '',
  prochaine_action: '', responsable: '', echeance: '', liberation_projetee_base: '',
  liberation_projetee_accel: '', date_liberation_effective: '', alerte_dup: '',
  niveau_risque: '', observations: '',
}
const form = reactive({ ...empty })

const editedParcelle = computed(() => ({
  nom_propriete: form.nom_propriete,
  code_parcelle: form.code_parcelle,
  nature_bien: form.nature_bien,
  site_nom: sites.value.find((s) => s.id === Number(form.site_id))?.nom || '',
}))

const page = ref(1)
const perPage = 8
const totalPages = computed(() => Math.max(1, Math.ceil(parcelles.value.length / perPage)))
const paginated = computed(() => parcelles.value.slice((page.value - 1) * perPage, page.value * perPage))
const rangeStart = computed(() => (parcelles.value.length ? (page.value - 1) * perPage + 1 : 0))
const rangeEnd = computed(() => Math.min(page.value * perPage, parcelles.value.length))
watch(totalPages, (t) => { if (page.value > t) page.value = t })

function goPage(p) { page.value = Math.min(Math.max(1, p), totalPages.value) }

const refByStatut = computed(() => Object.fromEntries(statuts.value.map((s) => [s.statut, s])))
const selectedRef = computed(() => refByStatut.value[form.statut_juridique] || null)

function circuitBadge(c) {
  return { EXP: 'red', AFF: 'teal', COL: 'blue', DPU: 'gold', ADET: 'gray' }[c] || 'gray'
}
function risqueBadge(r) {
  const v = (r || '').toLowerCase()
  if (v.includes('critique')) return 'red'
  if (v.startsWith('élevé') || v.startsWith('eleve')) return 'orange'
  if (v.includes('moyen')) return 'gold'
  return 'green'
}
function fmtNum(v) {
  if (v == null) return '-'
  return new Intl.NumberFormat('fr-FR').format(v)
}

async function load() {
  loading.value = true
  try {
    const params = {}
    for (const [k, v] of Object.entries(filters)) if (v) params[k] = v
    const { data } = await api.get('/api/parcelles', { params })
    parcelles.value = data
    page.value = 1
  } finally {
    loading.value = false
  }
}

async function loadRefs() {
  const [s, d, r, c, rg] = await Promise.all([
    props.daoId ? api.get(`/api/daos/${props.daoId}/sites`) : api.get('/api/sites'),
    api.get('/api/daos'),
    api.get('/api/ref/statuts-juridiques'),
    api.get('/api/ref/circuits'),
    api.get('/api/regions'),
  ])
  sites.value = s.data
  daos.value = d.data
  statuts.value = r.data
  circuits.value = c.data
  pRegions.value = rg.data
}

async function loadPDistricts(regionNom) {
  pDistricts.value = []
  pCommunes.value = []
  if (!regionNom) return
  const reg = pRegions.value.find((x) => x.nom === regionNom)
  if (!reg) return
  const { data } = await api.get('/api/districts', { params: { region_id: reg.id } })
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
  form.district = ''
  form.commune = ''
  loadPDistricts(form.region)
}
function onFormDistrictChange() {
  form.commune = ''
  loadPCommunes(form.district)
}

function resetFilters() {
  filters.q = ''
  filters.site_id = ''
  filters.dao_id = props.daoId ? String(props.daoId) : ''
  filters.statut_juridique = ''
  filters.circuit = ''
  filters.niveau_risque = ''
  load()
}

function openCreate() {
  Object.assign(form, empty)
  if (props.daoId) form.dao_id = props.daoId
  if (filters.site_id) form.site_id = Number(filters.site_id)
  editingId.value = null
  error.value = ''
  pDistricts.value = []
  pCommunes.value = []
  showForm.value = true
}

async function openEdit(p) {
  Object.assign(form, empty, p)
  editingId.value = p.id
  error.value = ''
  showForm.value = true
  await loadPDistricts(form.region)
  await loadPCommunes(form.district)
}

function applyReferentiel() {
  const ref = selectedRef.value
  if (ref) {
    form.nature_bien = ref.nature_bien
    form.circuit = ref.circuit
  }
}

function onParcelleStats(s) {
  form.etape_actuelle = s.etape_actuelle
  form.pct_avancement = s.pct_avancement
}

function onTransition(info) {
  if (!info) return
  form.circuit = info.circuit || form.circuit
  form.statut_juridique = info.statut_juridique || form.statut_juridique
}

async function save() {
  error.value = ''
  const payload = { ...form }
  Object.keys(payload).forEach((k) => { if (payload[k] === '') payload[k] = null })
  for (const k of ['site_id', 'dao_id']) if (payload[k] != null) payload[k] = Number(payload[k])
  for (const k of ['surface_totale_m2', 'superficie_projet_m2', 'pct_emprise', 'pct_avancement', 'nb_pap']) {
    if (payload[k] != null) payload[k] = Number(payload[k])
  }
  try {
    if (editingId.value) await api.put(`/api/parcelles/${editingId.value}`, payload)
    else await api.post('/api/parcelles', payload)
    showForm.value = false
    await load()
  } catch (e) {
    error.value = e.response?.data?.detail || "Erreur lors de l'enregistrement"
  }
}

async function remove(p) {
  if (!confirm(`Supprimer la parcelle ${p.code_parcelle || p.numero_ep || p.id} ?`)) return
  await api.delete(`/api/parcelles/${p.id}`)
  await load()
}

const importInput = ref(null)
const importResult = ref(null)
const importing = ref(false)

function triggerImport() { if (importInput.value) importInput.value.click() }

async function onImportFiles(e) {
  const files = Array.from(e.target.files || [])
  if (!files.length) return
  importing.value = true
  importResult.value = null
  try {
    const fd = new FormData()
    for (const f of files) fd.append('files', f)
    const { data } = await api.post('/api/imports/foncier', fd)
    importResult.value = data
    await Promise.all([load(), loadRefs()])
  } catch (err) {
    importResult.value = { error: err.response?.data?.detail || "Erreur lors de l'import" }
  } finally {
    importing.value = false
    e.target.value = ''
  }
}

onMounted(async () => { await Promise.all([load(), loadRefs()]) })
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1 v-if="!embedded">Parcelles</h1>
        <h2 v-else style="margin: 0">{{ daoId ? 'Parcelles du DAO' : 'Parcelles' }}</h2>
        <div class="sub">État parcellaire — statut juridique, nature du bien et circuit de procédure</div>
      </div>
      <button v-if="auth.isEditor" class="btn success" @click="triggerImport" :disabled="importing">
        {{ importing ? 'Import en cours...' : 'Importer classeurs foncier' }}
      </button>
      <input ref="importInput" type="file" accept=".xlsx,.xlsm" multiple hidden @change="onImportFiles" />
      <button v-if="auth.isEditor" class="btn" @click="openCreate">+ Nouvelle parcelle</button>
    </div>

    <div v-if="importResult" class="import-result" :class="{ error: importResult.error }">
      <template v-if="importResult.error">{{ importResult.error }}</template>
      <template v-else>
        <strong>{{ importResult.parcelles }}</strong> parcelle(s), <strong>{{ importResult.paps }}</strong> PAP,
        <strong>{{ importResult.sites }}</strong> site(s) importé(s) depuis {{ importResult.fichiers }} fichier(s).
      </template>
      <button class="btn secondary small" style="margin-left: 8px" @click="importResult = null">OK</button>
    </div>

    <div class="card">
      <div class="filters">
        <div class="field grow"><label>Recherche</label><input v-model="filters.q" placeholder="Réf., EP, propriétaire..." @keyup.enter="load" /></div>
        <div class="field"><label>Site</label>
          <select v-model="filters.site_id" @change="load">
            <option value="">Tous</option>
            <option v-for="s in sites" :key="s.id" :value="s.id">{{ s.code ? s.code + ' — ' : '' }}{{ s.nom }}</option>
          </select>
        </div>
        <div v-if="!daoId" class="field"><label>DAO</label>
          <select v-model="filters.dao_id" @change="load">
            <option value="">Tous</option>
            <option v-for="d in daos" :key="d.id" :value="d.id">{{ d.numero }}</option>
          </select>
        </div>
        <div class="field"><label>Statut juridique</label>
          <select v-model="filters.statut_juridique" @change="load">
            <option value="">Tous</option>
            <option v-for="r in statuts" :key="r.id" :value="r.statut">{{ r.statut }}</option>
          </select>
        </div>
        <div class="field"><label>Circuit</label>
          <select v-model="filters.circuit" @change="load">
            <option value="">Tous</option>
            <option v-for="c in circuits" :key="c" :value="c">{{ c }}</option>
          </select>
        </div>
        <div class="field"><label>Risque</label>
          <select v-model="filters.niveau_risque" @change="load">
            <option value="">Tous</option>
            <option v-for="r in RISQUES" :key="r" :value="r">{{ r }}</option>
          </select>
        </div>
        <button class="btn secondary" @click="load">Filtrer</button>
        <button class="btn secondary" @click="resetFilters">Réinitialiser</button>
      </div>

      <table>
        <thead>
          <tr>
            <th>Réf.</th><th>Site</th><th>DAO</th><th>EP</th><th>Référence foncière</th>
            <th>Statut juridique</th><th>Circuit</th><th class="num">Projet m²</th>
            <th>Étape actuelle</th><th>Risque</th><th class="actions-col"></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in paginated" :key="p.id">
            <td><span class="ref">{{ p.code_parcelle || '-' }}</span></td>
            <td>
              <router-link v-if="p.site_id" :to="`/sites/${p.site_id}`">{{ p.site_nom || p.site_id }}</router-link>
              <span v-else class="muted">-</span>
            </td>
            <td>
              <router-link v-if="p.dao_id" :to="`/daos/${p.dao_id}`">{{ p.dao_numero || p.dao_id }}</router-link>
              <span v-else class="muted">-</span>
            </td>
            <td>{{ p.numero_ep || '-' }}</td>
            <td>{{ p.reference_titre || '-' }}</td>
            <td>{{ p.statut_juridique || '-' }}</td>
            <td><span v-if="p.circuit" class="badge" :class="circuitBadge(p.circuit)">{{ p.circuit }}</span><span v-else class="muted">-</span></td>
            <td class="num">{{ fmtNum(p.superficie_projet_m2 ?? p.surface_emprise_m2) }}</td>
            <td class="muted">{{ p.etape_actuelle || '-' }}</td>
            <td><span v-if="p.niveau_risque" class="badge" :class="risqueBadge(p.niveau_risque)">{{ p.niveau_risque }}</span><span v-else class="muted">-</span></td>
            <td class="actions-col">
              <div class="row-actions" v-if="auth.isEditor">
                <button class="icon-btn warning" title="Éditer" @click="openEdit(p)">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9" /><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z" /></svg>
                </button>
                <button class="icon-btn danger" title="Supprimer" @click="remove(p)">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" /><path d="M10 11v6M14 11v6" /></svg>
                </button>
              </div>
            </td>
          </tr>
          <tr v-if="!parcelles.length && !loading"><td colspan="11" class="empty-state">Aucune parcelle</td></tr>
        </tbody>
      </table>

      <div v-if="parcelles.length" class="pagination">
        <span class="muted">Affichage {{ rangeStart }}–{{ rangeEnd }} sur {{ parcelles.length }}</span>
        <div class="pager">
          <button class="icon-btn" :disabled="page === 1" @click="goPage(page - 1)">‹</button>
          <button v-for="p in totalPages" :key="p" class="page-btn" :class="{ active: p === page }" @click="goPage(p)">{{ p }}</button>
          <button class="icon-btn" :disabled="page === totalPages" @click="goPage(page + 1)">›</button>
        </div>
      </div>
    </div>

    <div v-if="showForm" class="card">
      <h2>{{ editingId ? 'Modifier' : 'Nouvelle' }} parcelle</h2>
      <div v-if="error" class="error">{{ error }}</div>
      <div class="form-grid">
        <div class="form-section">Identification</div>
        <div class="field"><label>ID parcelle</label><input v-model="form.code_parcelle" placeholder="F-MAJ-01" :disabled="!!editingId" /></div>
        <div class="field"><label>Site *</label>
          <select v-model="form.site_id">
            <option value="">-</option>
            <option v-for="s in sites" :key="s.id" :value="s.id">{{ s.code ? s.code + ' — ' : '' }}{{ s.nom }}</option>
          </select>
        </div>
        <div class="field"><label>DAO (auto)</label>
          <select v-model="form.dao_id">
            <option value="">-</option>
            <option v-for="d in daos" :key="d.id" :value="d.id">{{ d.numero }}</option>
          </select>
        </div>
        <div class="field"><label>EP n°</label><input v-model="form.numero_ep" /></div>
        <div class="field-row field-row-2">
          <div class="field"><label>Référence foncière</label><input v-model="form.reference_titre" placeholder="TN° / CF / PC" /></div>
          <div class="field"><label>Nom de la propriété</label><input v-model="form.nom_propriete" /></div>
        </div>
        <div class="field-row field-row-4">
          <div class="field"><label>Région</label>
            <select v-model="form.region" @change="onFormRegionChange">
              <option value="">-</option>
              <option v-for="r in pRegions" :key="r.id" :value="r.nom">{{ r.nom }}</option>
            </select>
          </div>
          <div class="field"><label>District</label>
            <select v-model="form.district" @change="onFormDistrictChange">
              <option value="">-</option>
              <option v-for="d in pDistricts" :key="d.id" :value="d.nom">{{ d.nom }}</option>
            </select>
          </div>
          <div class="field"><label>Commune</label>
            <select v-model="form.commune">
              <option value="">-</option>
              <option v-for="c in pCommunes" :key="c.id" :value="c.nom">{{ c.nom }}</option>
            </select>
          </div>
          <div class="field"><label>Fokontany</label>
            <input v-model="form.fokontany" list="parcelle-fokontany" />
            <datalist id="parcelle-fokontany"><option v-for="f in fokontanyOptions" :key="f" :value="f" /></datalist>
          </div>
        </div>

        <div class="form-section">Situation juridique</div>
        <div class="field"><label>Statut juridique</label>
          <select v-model="form.statut_juridique" @change="applyReferentiel">
            <option value="">-</option>
            <option v-for="r in statuts" :key="r.id" :value="r.statut">{{ r.statut }}</option>
          </select>
        </div>
        <div class="field"><label>Nature du bien (auto)</label><input :value="form.nature_bien" readonly /></div>
        <div class="field"><label>Circuit (auto)</label><input :value="form.circuit" readonly /></div>
        <div class="field"><label>Propriétaire(s) inscrit(s) au CSJ</label><input v-model="form.proprietaire" /></div>
        <div class="field"><label>Date du CSJ</label><input type="date" v-model="form.date_csj" /></div>
        <div class="field full"><label>Charges et inscriptions (hypothèque, bail, opposition)</label><input v-model="form.charges_inscriptions" /></div>
        <div class="field"><label>Concordance CSJ / occupant réel</label>
          <select v-model="form.concordance_csj"><option value="">-</option><option v-for="c in CONCORDS" :key="c" :value="c">{{ c }}</option></select>
        </div>
        <div class="form-section">Superficies et biens</div>
        <div class="field"><label>Superficie totale propriété (m²)</label><input type="number" step="0.01" v-model="form.surface_totale_m2" /></div>
        <div class="field"><label>Superficie projet (m²)</label><input type="number" step="0.01" v-model="form.superficie_projet_m2" /></div>
        <div class="field"><label>Reliquat viable ?</label><input v-model="form.reliquat_viable" /></div>
        <div class="field full"><label>Ouvrage / consistance</label><textarea rows="2" v-model="form.ouvrage"></textarea></div>
        <div class="field full"><label>Mises en valeur sur l'emprise (bâti, cultures, arbres…)</label><textarea rows="2" v-model="form.mises_en_valeur"></textarea></div>

        <div class="form-section">Procédure</div>
        <div class="field"><label>Nb PAP (auto)</label><input type="number" v-model="form.nb_pap" disabled /></div>
        <div class="field span-2"><label>Étape actuelle</label><input v-model="form.etape_actuelle" disabled /></div>
        <div class="field"><label>% avancement (auto)</label>
          <div class="progress" :title="(form.pct_avancement || 0) + '%'"><span :style="{ width: Math.min(100, Number(form.pct_avancement) || 0) + '%' }"></span></div>
          <small class="muted">{{ form.pct_avancement || 0 }} %</small>
        </div>
        <div class="field"><label>Date de l'étape</label><input type="date" v-model="form.date_etape" /></div>
        <div class="field full"><label>Prochaine action</label><input v-model="form.prochaine_action" /></div>
        <div class="field"><label>Responsable</label><input v-model="form.responsable" /></div>
        <div class="field"><label>Échéance</label><input type="date" v-model="form.echeance" /></div>
        <div class="field"><label>Date libération effective</label><input type="date" v-model="form.date_liberation_effective" /></div>
        <div class="field"><label>Libération projetée (base)</label><input type="date" v-model="form.liberation_projetee_base" /></div>
        <div class="field"><label>Libération projetée (accéléré)</label><input type="date" v-model="form.liberation_projetee_accel" /></div>

        <div class="form-section">Pilotage</div>
        <div class="field"><label>Niveau de risque</label>
          <select v-model="form.niveau_risque"><option value="">-</option><option v-for="r in RISQUES" :key="r" :value="r">{{ r }}</option></select>
        </div>
        <div class="field full"><label>Observations / blocages</label><textarea rows="2" v-model="form.observations"></textarea></div>

        <ParcelleEtapes v-if="editingId && form.circuit" :parcelle-id="Number(editingId)" :circuit="form.circuit" @stats="onParcelleStats" @transition="onTransition" />
        <ParcellePaps v-if="editingId" :parcelle-id="Number(editingId)" :parcelle="editedParcelle" />
      </div>
      <div style="margin-top: 16px" class="row-actions">
        <button class="btn success" @click="save">Enregistrer</button>
        <button class="btn secondary" @click="showForm = false">Annuler</button>
      </div>
    </div>
  </div>
</template>
