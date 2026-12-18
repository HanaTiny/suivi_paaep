<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import api from '../api/client'
import { useAuthStore } from '../stores/auth'

const props = defineProps({
  daoId: { type: Number, default: null },
  embedded: Boolean,
})

const auth = useAuthStore()

const paps = ref([])
const parcelles = ref([])
const loading = ref(false)
const showForm = ref(false)
const editingId = ref(null)
const error = ref('')

const filters = reactive({ q: '', parcelle_id: '', site_id: '', vulnerable: '', statut_plainte: '' })

const VULN = ['Oui', 'Non', 'À vérifier']
const NES5 = ['a – droit formel', 'b – droit reconnaissable / revendiqué', 'c – sans droit (mises en valeur)']
const QUALITES = ['Propriétaire inscrit', 'Propriétaire inscrit (personne morale)', 'Co-indivisaire', 'Héritier / ayant droit', 'Occupant sans titre', 'Locataire / exploitant', 'Usufruitier / bénéficiaire de bail', 'Activité économique (commerce, étal)']
const MODES = ['Virement bancaire', 'Bon de caisse', 'Mobile money', 'Consignation (refus / litige)', 'Recours judiciaire']
const PLAINTES = ['Aucune', 'Ouverte', 'En traitement', 'Résolue']

const empty = {
  code_pap: '', parcelle_id: '', nom: '', qualite: '', inscrit_csj: '', pieces_justificatives: '',
  categorie_nes5: '', vulnerable: '', motif_vulnerabilite: '', terrain_perdu_m2: '', bati: '',
  cultures_arbres: '', perte_revenus: '', indemnite_cae: '', complement_pr: '', assistance_prms: '',
  total: '', accord_pv_date: '', dossier_paiement: '', transmis_tresor: '', paiement_effectif: '',
  mode_paiement: '', numero_plainte: '', statut_plainte: '', liberation_date: '', observations: '',
}
const form = reactive({ ...empty })

const page = ref(1)
const perPage = 15
const totalPages = computed(() => Math.max(1, Math.ceil(paps.value.length / perPage)))
const paginated = computed(() => paps.value.slice((page.value - 1) * perPage, page.value * perPage))
const rangeStart = computed(() => (paps.value.length ? (page.value - 1) * perPage + 1 : 0))
const rangeEnd = computed(() => Math.min(page.value * perPage, paps.value.length))
watch(totalPages, (t) => { if (page.value > t) page.value = t })
function goPage(p) { page.value = Math.min(Math.max(1, p), totalPages.value) }

const totalCalcule = computed(() => {
  const v = [form.indemnite_cae, form.complement_pr, form.assistance_prms]
    .map((x) => Number(x)).filter((x) => !Number.isNaN(x))
  return v.reduce((a, b) => a + b, 0)
})

const selectedParcelle = computed(
  () => parcelles.value.find((p) => Number(p.id) === Number(form.parcelle_id)) || null
)

function fmtMoney(v) {
  if (v == null || v === '') return '-'
  return new Intl.NumberFormat('fr-FR').format(v) + ' Ar'
}
function vulnBadge(v) {
  if (v === 'Oui') return 'red'
  if (v === 'À vérifier') return 'orange'
  return 'green'
}

async function load() {
  loading.value = true
  try {
    const params = {}
    for (const [k, v] of Object.entries(filters)) if (v) params[k] = v
    if (props.daoId) params.dao_id = props.daoId
    const { data } = await api.get('/api/paps', { params })
    paps.value = data
    page.value = 1
  } finally {
    loading.value = false
  }
}

async function loadRefs() {
  const { data } = await api.get('/api/parcelles', props.daoId ? { params: { dao_id: props.daoId } } : undefined)
  parcelles.value = data
}

function resetFilters() {
  Object.assign(filters, { q: '', parcelle_id: '', site_id: '', vulnerable: '', statut_plainte: '' })
  load()
}

function openCreate() {
  Object.assign(form, empty)
  editingId.value = null
  error.value = ''
  showForm.value = true
}

function openEdit(p) {
  Object.assign(form, empty, p)
  editingId.value = p.id
  error.value = ''
  showForm.value = true
}

async function save() {
  error.value = ''
  const payload = { ...form }
  Object.keys(payload).forEach((k) => { if (payload[k] === '') payload[k] = null })
  if (payload.parcelle_id != null) payload.parcelle_id = Number(payload.parcelle_id)
  for (const k of ['terrain_perdu_m2', 'indemnite_cae', 'complement_pr', 'assistance_prms']) {
    if (payload[k] != null) payload[k] = Number(payload[k])
  }
  payload.total = totalCalcule.value || null
  try {
    if (editingId.value) await api.put(`/api/paps/${editingId.value}`, payload)
    else await api.post('/api/paps', payload)
    showForm.value = false
    await load()
  } catch (e) {
    error.value = e.response?.data?.detail || "Erreur lors de l'enregistrement"
  }
}

async function remove(p) {
  if (!confirm(`Supprimer la PAP ${p.code_pap || p.nom} ?`)) return
  await api.delete(`/api/paps/${p.id}`)
  await load()
}

onMounted(async () => { await Promise.all([load(), loadRefs()]) })
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1 v-if="!embedded">PAP</h1>
        <h2 v-else style="margin: 0">{{ daoId ? 'PAP du DAO' : 'PAP' }}</h2>
        <div class="sub">Personnes affectées par le projet — éligibilité NES 5, pertes, compensation et paiement</div>
      </div>
      <button v-if="auth.isEditor" class="btn" @click="openCreate">+ Nouvelle PAP</button>
    </div>

    <div class="card">
      <div class="filters">
        <div class="field grow"><label>Recherche</label><input v-model="filters.q" placeholder="Réf. ou nom..." @keyup.enter="load" /></div>
        <div class="field"><label>Parcelle</label>
          <select v-model="filters.parcelle_id" @change="load">
            <option value="">Toutes</option>
            <option v-for="p in parcelles" :key="p.id" :value="p.id">{{ p.code_parcelle || p.numero_ep || p.id }}</option>
          </select>
        </div>
        <div class="field"><label>Vulnérable</label>
          <select v-model="filters.vulnerable" @change="load"><option value="">Tous</option><option v-for="v in VULN" :key="v" :value="v">{{ v }}</option></select>
        </div>
        <div class="field"><label>Plainte</label>
          <select v-model="filters.statut_plainte" @change="load"><option value="">Toutes</option><option v-for="p in PLAINTES" :key="p" :value="p">{{ p }}</option></select>
        </div>
        <button class="btn secondary" @click="load">Filtrer</button>
        <button class="btn secondary" @click="resetFilters">Réinitialiser</button>
      </div>

      <table>
        <thead>
          <tr>
            <th>Réf.</th><th>Nom / raison sociale</th><th>Parcelle</th><th>Site</th>
            <th>Qualité</th><th>NES 5</th><th>Vulnérable</th><th class="num">Total</th>
            <th>Plainte</th><th class="actions-col"></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in paginated" :key="p.id">
            <td><span class="ref">{{ p.code_pap || '-' }}</span></td>
            <td class="strong">{{ p.nom }}</td>
            <td>{{ p.parcelle_code || '-' }}</td>
            <td>{{ p.site_nom || '-' }}</td>
            <td>{{ p.qualite || '-' }}</td>
            <td class="muted">{{ p.categorie_nes5 || '-' }}</td>
            <td><span v-if="p.vulnerable" class="badge" :class="vulnBadge(p.vulnerable)">{{ p.vulnerable }}</span><span v-else class="muted">-</span></td>
            <td class="num">{{ p.total != null ? fmtMoney(p.total) : '-' }}</td>
            <td>{{ p.statut_plainte || '-' }}</td>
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
          <tr v-if="!paps.length && !loading"><td colspan="10" class="empty-state">Aucune PAP</td></tr>
        </tbody>
      </table>

      <div v-if="paps.length" class="pagination">
        <span class="muted">Affichage {{ rangeStart }}–{{ rangeEnd }} sur {{ paps.length }}</span>
        <div class="pager">
          <button class="icon-btn" :disabled="page === 1" @click="goPage(page - 1)">‹</button>
          <button v-for="p in totalPages" :key="p" class="page-btn" :class="{ active: p === page }" @click="goPage(p)">{{ p }}</button>
          <button class="icon-btn" :disabled="page === totalPages" @click="goPage(page + 1)">›</button>
        </div>
      </div>
    </div>

    <div v-if="showForm" class="card">
      <h2>{{ editingId ? 'Modifier' : 'Nouvelle' }} PAP</h2>
      <div v-if="error" class="error">{{ error }}</div>
      <div class="form-grid">
        <div class="form-section">Identification</div>
        <div class="field"><label>ID PAP</label><input v-model="form.code_pap" placeholder="PAP-..." /></div>
        <div class="field"><label>ID parcelle *</label>
          <select v-model="form.parcelle_id">
            <option value="">-</option>
            <option v-for="p in parcelles" :key="p.id" :value="p.id">{{ p.code_parcelle || p.numero_ep || p.id }}</option>
          </select>
        </div>
        <div class="field"><label>ID site (auto)</label><input :value="selectedParcelle?.site_id || ''" readonly /></div>
        <div class="field"><label>Site (auto)</label><input :value="selectedParcelle?.site_nom || ''" readonly /></div>
        <div class="field"><label>Nature du bien (auto)</label><input :value="selectedParcelle?.nature_bien || ''" readonly /></div>
        <div class="field full"><label>Nom et prénoms / raison sociale *</label><input v-model="form.nom" /></div>
        <div class="field"><label>Qualité</label>
          <select v-model="form.qualite"><option value="">-</option><option v-for="q in QUALITES" :key="q" :value="q">{{ q }}</option></select>
        </div>
        <div class="field"><label>Inscrit au CSJ ?</label>
          <select v-model="form.inscrit_csj"><option value="">-</option><option value="Oui">Oui</option><option value="Non">Non</option></select>
        </div>
        <div class="field full"><label>Pièces justificatives (CIN, acte de notoriété, jugement d'hérédité…)</label><input v-model="form.pieces_justificatives" /></div>

        <div class="form-section">Éligibilité NES 5</div>
        <div class="field"><label>Catégorie NES 5</label>
          <select v-model="form.categorie_nes5"><option value="">-</option><option v-for="n in NES5" :key="n" :value="n">{{ n }}</option></select>
        </div>
        <div class="field"><label>Vulnérable ?</label>
          <select v-model="form.vulnerable"><option value="">-</option><option v-for="v in VULN" :key="v" :value="v">{{ v }}</option></select>
        </div>
        <div class="field"><label>Motif de vulnérabilité</label><input v-model="form.motif_vulnerabilite" /></div>

        <div class="form-section">Paiement et libération</div>
        <div class="field"><label>Accord / PV de négociation signé (date)</label><input type="date" v-model="form.accord_pv_date" /></div>
        <div class="field"><label>Dossier de paiement constitué</label>
          <select v-model="form.dossier_paiement"><option value="">-</option><option value="Oui">Oui</option><option value="Non">Non</option></select>
        </div>
        <div class="field"><label>Transmis au Trésor (date)</label><input type="date" v-model="form.transmis_tresor" /></div>
        <div class="field"><label>Paiement effectif (date)</label><input type="date" v-model="form.paiement_effectif" /></div>
        <div class="field"><label>Mode de paiement</label>
          <select v-model="form.mode_paiement"><option value="">-</option><option v-for="m in MODES" :key="m" :value="m">{{ m }}</option></select>
        </div>
        <div class="field"><label>Libération (date)</label><input type="date" v-model="form.liberation_date" /></div>

        <div class="form-section">Plainte</div>
        <div class="field"><label>N° plainte MGP</label><input v-model="form.numero_plainte" /></div>
        <div class="field"><label>Statut plainte</label>
          <select v-model="form.statut_plainte"><option value="">-</option><option v-for="p in PLAINTES" :key="p" :value="p">{{ p }}</option></select>
        </div>
        <div class="field full"><label>Observations</label><textarea rows="2" v-model="form.observations"></textarea></div>
      </div>
      <div style="margin-top: 16px" class="row-actions">
        <button class="btn success" @click="save">Enregistrer</button>
        <button class="btn secondary" @click="showForm = false">Annuler</button>
      </div>
    </div>
  </div>
</template>
