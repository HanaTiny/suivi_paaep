<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import api from '../api/client'
import { useAuthStore } from '../stores/auth'

const props = defineProps({ siteId: { type: Number, required: true } })
const auth = useAuthStore()

const parcelles = ref([])
const daos = ref([])
const statutsJuridiques = ref([])
const pRegions = ref([])
const pDistricts = ref([])
const pCommunes = ref([])
const error = ref('')
const showForm = ref(false)
const editingId = ref(null)

const RISQUES = ['Critique', 'Élevé', 'Moyen à élevé', 'Moyen', 'Faible à moyen', 'Faible']
const CONCORDS = ['Oui', 'Non – succession', 'Non – indivision', 'Non – vente non mutée', 'Propriétaire inconnu', 'À vérifier']

const empty = {
  code_parcelle: '', numero_ep: '', reference_titre: '', region: '', district: '', commune: '', fokontany: '', nom_propriete: '',
  statut_juridique: '', nature_bien: '', circuit: '', proprietaire: '', ayant_droit: '',
  date_csj: '', charges_inscriptions: '', concordance_csj: '', anomalie_documentaire: '', reconstitution: '',
  surface_totale_m2: '', superficie_projet_m2: '', surface_emprise_m2: '', pct_emprise: '', type_emprise: '',
  reliquat_viable: '', ouvrage: '', mises_en_valeur: '',
  nb_pap: 0, etape_actuelle: '', pct_avancement: '', date_etape: '', prochaine_action: '',
  responsable: '', echeance: '', date_liberation_effective: '', niveau_risque: '', observations: '',
  statut: '', montant_indemnisation: '', statut_paiement: '', source_statut: '', qualite_donnee: 'saisie', dao_id: null,
}
const form = reactive({ ...empty })
const fokontanyOptions = computed(() => [...new Set(parcelles.value.map((p) => p.fokontany).filter(Boolean))].sort())
const refByStatut = computed(() => Object.fromEntries(statutsJuridiques.value.map((s) => [s.statut, s])))

function circuitBadge(c) {
  return { EXP: 'red', AFF: 'teal', COL: 'blue', DPU: 'gold', ADET: 'gray' }[c] || 'gray'
}
function applyReferentiel() {
  const r = refByStatut.value[form.statut_juridique]
  if (r) { form.nature_bien = r.nature_bien; form.circuit = r.circuit }
}

async function load() {
  if (!props.siteId) { parcelles.value = []; return }
  const { data } = await api.get('/api/parcelles', { params: { site_id: props.siteId } })
  parcelles.value = data
}
async function loadRefs() {
  const [s, sj, rg] = await Promise.all([
    api.get(`/api/sites/${props.siteId}`),
    api.get('/api/ref/statuts-juridiques'),
    api.get('/api/regions'),
  ])
  daos.value = s.data.daos || []
  statutsJuridiques.value = sj.data
  pRegions.value = rg.data
}
async function loadPDistricts(regionNom) {
  pDistricts.value = []
  pCommunes.value = []
  if (!regionNom) return
  const r = pRegions.value.find((x) => x.nom === regionNom)
  if (!r) return
  pDistricts.value = (await api.get('/api/districts', { params: { region_id: r.id } })).data
}
async function loadPCommunes(districtNom) {
  pCommunes.value = []
  if (!districtNom) return
  const d = pDistricts.value.find((x) => x.nom === districtNom)
  if (!d) return
  pCommunes.value = (await api.get('/api/communes', { params: { district_id: d.id, limit: 2000 } })).data
}
function onRegionChange() { form.district = ''; form.commune = ''; loadPDistricts(form.region) }
function onDistrictChange() { form.commune = ''; loadPCommunes(form.district) }

function onStats(s) { form.etape_actuelle = s.etape_actuelle; form.pct_avancement = s.pct_avancement }

function openCreate() {
  Object.assign(form, empty)
  editingId.value = null
  pDistricts.value = []
  pCommunes.value = []
  error.value = ''
  showForm.value = true
}
async function openEdit(p) {
  const data = { ...empty }
  for (const k of Object.keys(empty)) if (p[k] !== undefined && p[k] !== null) data[k] = p[k]
  Object.assign(form, data)
  editingId.value = p.id
  error.value = ''
  showForm.value = true
  await loadPDistricts(form.region)
  await loadPCommunes(form.district)
}

async function save() {
  error.value = ''
  const payload = { ...form, site_id: props.siteId }
  Object.keys(payload).forEach((k) => { if (payload[k] === '') payload[k] = null })
  for (const k of ['surface_totale_m2', 'superficie_projet_m2', 'surface_emprise_m2', 'pct_emprise', 'montant_indemnisation', 'pct_avancement', 'nb_pap']) {
    if (payload[k] != null) payload[k] = Number(payload[k])
  }
  if (payload.dao_id != null) payload.dao_id = Number(payload.dao_id)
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

watch(() => props.siteId, async () => { await Promise.all([load(), loadRefs()]) })
onMounted(async () => { await Promise.all([load(), loadRefs()]) })
</script>

<template>
  <div class="site-parcelles">
    <div class="page-head">
      <div style="display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap">
        <h3 style="margin: 0">Parcelles du site</h3>
        <span class="sub">{{ parcelles.length }} parcelle(s)</span>
      </div>
      <button v-if="auth.isEditor" class="btn secondary small" @click="openCreate">+ Ajouter parcelle</button>
    </div>

    <table class="table-hover">
      <thead>
        <tr><th>Réf.</th><th>EP</th><th>Propriétaire</th><th>Statut juridique</th><th>Circuit</th><th class="num">Projet m²</th><th>Libération</th><th class="actions-col"></th></tr>
      </thead>
      <tbody>
        <tr v-for="p in parcelles" :key="p.id">
          <td><span class="ref">{{ p.code_parcelle || '-' }}</span></td>
          <td>{{ p.numero_ep || '-' }}</td>
          <td>{{ p.proprietaire || '-' }}</td>
          <td>{{ p.statut_juridique || '-' }}</td>
          <td><span v-if="p.circuit" class="badge" :class="circuitBadge(p.circuit)">{{ p.circuit }}</span><span v-else class="muted">-</span></td>
          <td class="num">{{ p.superficie_projet_m2 ?? p.surface_emprise_m2 ?? '-' }}</td>
          <td>{{ p.date_liberation_effective || '-' }}</td>
          <td class="actions-col">
            <div class="row-actions" v-if="auth.isEditor">
              <button class="icon-btn warning" title="Modifier" @click="openEdit(p)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9" /><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z" /></svg>
              </button>
              <button class="icon-btn danger" title="Supprimer" @click="remove(p)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" /><path d="M10 11v6M14 11v6" /></svg>
              </button>
            </div>
          </td>
        </tr>
        <tr v-if="!parcelles.length"><td colspan="8" class="muted">Aucune parcelle pour ce site.</td></tr>
      </tbody>
    </table>

    <div v-if="showForm" class="parcelle-modal-overlay" @click.self="showForm = false">
      <div class="modal modal-lg">
        <div class="modal-head">
          <h3>{{ editingId ? 'Modifier' : 'Nouvelle' }} parcelle</h3>
          <button class="icon-btn" @click="showForm = false" title="Fermer">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12" /></svg>
          </button>
        </div>
        <div class="modal-body">
          <div v-if="error" class="error">{{ error }}</div>
          <div class="form-grid">
            <div class="form-section">Identification</div>
            <div class="field"><label>ID parcelle</label><input v-model="form.code_parcelle" :disabled="!!editingId" /></div>
            <div class="field"><label>DAO (auto)</label>
              <select v-model="form.dao_id"><option :value="null">-</option><option v-for="d in daos" :key="d.id" :value="d.id">{{ d.numero }}</option></select>
            </div>
            <div class="field"><label>EP n°</label><input v-model="form.numero_ep" /></div>
            <div class="field-row field-row-2">
              <div class="field"><label>Référence foncière</label><input v-model="form.reference_titre" /></div>
              <div class="field"><label>Nom de la propriété</label><input v-model="form.nom_propriete" /></div>
            </div>
            <div class="field-row field-row-4">
              <div class="field"><label>Région</label>
                <select v-model="form.region" @change="onRegionChange"><option value="">-</option><option v-for="r in pRegions" :key="r.id" :value="r.nom">{{ r.nom }}</option></select>
              </div>
              <div class="field"><label>District</label>
                <select v-model="form.district" @change="onDistrictChange"><option value="">-</option><option v-for="d in pDistricts" :key="d.id" :value="d.nom">{{ d.nom }}</option></select>
              </div>
              <div class="field"><label>Commune</label>
                <select v-model="form.commune"><option value="">-</option><option v-for="c in pCommunes" :key="c.id" :value="c.nom">{{ c.nom }}</option></select>
              </div>
              <div class="field"><label>Fokontany</label>
                <input v-model="form.fokontany" list="site-parcelle-fokontany" />
                <datalist id="site-parcelle-fokontany"><option v-for="f in fokontanyOptions" :key="f" :value="f" /></datalist>
              </div>
            </div>

            <div class="form-section">Situation juridique</div>
            <div class="field"><label>Statut juridique</label>
              <select v-model="form.statut_juridique" @change="applyReferentiel"><option value="">-</option><option v-for="r in statutsJuridiques" :key="r.id" :value="r.statut">{{ r.statut }}</option></select>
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

            <div class="form-section">Pilotage</div>
            <div class="field"><label>Niveau de risque</label>
              <select v-model="form.niveau_risque"><option value="">-</option><option v-for="r in RISQUES" :key="r" :value="r">{{ r }}</option></select>
            </div>
            <div class="field full"><label>Observations / blocages</label><textarea rows="2" v-model="form.observations"></textarea></div>
            <div class="field"><label>Statut connu à la reprise (source)</label><input v-model="form.source_statut" /></div>
            <div class="field"><label>Montant indemnisation</label><input type="number" v-model="form.montant_indemnisation" /></div>
            <div class="field"><label>Qualité donnée</label>
              <select v-model="form.qualite_donnee"><option value="saisie">saisie</option><option value="verifiee">verifiee</option><option value="estimee">estimee</option></select>
            </div>
          </div>
        </div>
        <div class="modal-foot">
          <button class="btn success" @click="save">Enregistrer</button>
          <button class="btn secondary" @click="showForm = false">Annuler</button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.site-parcelles { margin-top: 16px; border-top: 1px solid var(--border); padding-top: 16px; }
.parcelle-modal-overlay { position: fixed; inset: 0; z-index: 1000; background: rgba(15, 23, 42, 0.5); display: flex; align-items: flex-start; justify-content: center; padding: 60px 20px; overflow-y: auto; }
</style>
