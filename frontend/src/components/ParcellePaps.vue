<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import api from '../api/client'
import { useAuthStore } from '../stores/auth'

const props = defineProps({
  parcelleId: { type: Number, default: null },
  parcelle: { type: Object, default: null },
})
const auth = useAuthStore()

const paps = ref([])
const error = ref('')
const showForm = ref(false)
const editingId = ref(null)

const VULN = ['Oui', 'Non', 'À vérifier']
const NES5 = ['a – droit formel', 'b – droit reconnaissable / revendiqué', 'c – sans droit (mises en valeur)']
const QUALITES = ['Propriétaire inscrit', 'Propriétaire inscrit (personne morale)', 'Co-indivisaire', 'Héritier / ayant droit', 'Occupant sans titre', 'Locataire / exploitant', 'Usufruitier / bénéficiaire de bail', 'Activité économique (commerce, étal)']
const MODES = ['Virement bancaire', 'Bon de caisse', 'Mobile money', 'Consignation (refus / litige)', 'Recours judiciaire']
const PLAINTES = ['Aucune', 'Ouverte', 'En traitement', 'Résolue']

const empty = {
  code_pap: '', nom: '', qualite: '', inscrit_csj: '', pieces_justificatives: '',
  categorie_nes5: '', vulnerable: '', motif_vulnerabilite: '', terrain_perdu_m2: '', bati: '',
  cultures_arbres: '', perte_revenus: '', indemnite_cae: '', complement_pr: '', assistance_prms: '',
  total: '', accord_pv_date: '', dossier_paiement: '', transmis_tresor: '', paiement_effectif: '',
  mode_paiement: '', numero_plainte: '', statut_plainte: '', liberation_date: '', observations: '',
}
const form = reactive({ ...empty })

const totalCalcule = computed(() => {
  const v = [form.indemnite_cae, form.complement_pr, form.assistance_prms]
    .map((x) => Number(x)).filter((x) => !Number.isNaN(x))
  return v.reduce((a, b) => a + b, 0)
})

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
  if (!props.parcelleId) { paps.value = []; return }
  const { data } = await api.get('/api/paps', { params: { parcelle_id: props.parcelleId } })
  paps.value = data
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
  const payload = { ...form, parcelle_id: props.parcelleId }
  Object.keys(payload).forEach((k) => { if (payload[k] === '') payload[k] = null })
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

watch(() => props.parcelleId, load)
onMounted(load)
</script>

<template>
  <div class="parcelle-paps">
    <div class="page-head">
      <div style="display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap">
        <h3 style="margin: 0">PAP de la parcelle</h3>
        <span class="sub">{{ parcelle?.nom_propriete || parcelle?.code_parcelle || '' }}</span>
      </div>
      <button v-if="auth.isEditor" class="btn secondary small" @click="openCreate">+ Ajouter PAP</button>
    </div>

    <table class="table-hover">
      <thead>
        <tr><th>Réf.</th><th>Nom / raison sociale</th><th>Qualité</th><th>NES 5</th><th>Vulnérable</th><th class="num">Total</th><th>Paiement</th><th class="actions-col"></th></tr>
      </thead>
      <tbody>
        <tr v-for="p in paps" :key="p.id">
          <td><span class="ref">{{ p.code_pap || '-' }}</span></td>
          <td class="strong">{{ p.nom }}</td>
          <td>{{ p.qualite || '-' }}</td>
          <td class="muted">{{ p.categorie_nes5 || '-' }}</td>
          <td><span v-if="p.vulnerable" class="badge" :class="vulnBadge(p.vulnerable)">{{ p.vulnerable }}</span><span v-else class="muted">-</span></td>
          <td class="num">{{ p.total != null ? fmtMoney(p.total) : '-' }}</td>
          <td>{{ p.paiement_effectif || '-' }}</td>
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
        <tr v-if="!paps.length"><td colspan="8" class="muted">Aucune PAP pour cette parcelle.</td></tr>
      </tbody>
    </table>

    <div v-if="showForm" class="pap-modal-overlay" @click.self="showForm = false">
      <div class="modal modal-lg">
        <div class="modal-head">
          <h3>{{ editingId ? 'Modifier' : 'Nouvelle' }} PAP</h3>
          <button class="icon-btn" @click="showForm = false" title="Fermer">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12" /></svg>
          </button>
        </div>
        <div class="modal-body">
          <div v-if="error" class="error">{{ error }}</div>
          <div class="form-grid">
            <div class="form-section">Identification</div>
            <div class="field"><label>ID PAP</label><input v-model="form.code_pap" /></div>
            <div class="field"><label>Site (auto)</label><input :value="parcelle?.site_nom || ''" readonly /></div>
            <div class="field"><label>Nature du bien (auto)</label><input :value="parcelle?.nature_bien || ''" readonly /></div>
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
        </div>
        <div class="modal-foot">
          <button class="btn success" :disabled="!form.nom" @click="save">Enregistrer</button>
          <button class="btn secondary" @click="showForm = false">Annuler</button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.parcelle-paps { grid-column: 1 / -1; border-top: 1px solid var(--border); margin-top: 10px; padding-top: 12px; }
.pap-modal-overlay { position: fixed; inset: 0; z-index: 1000; background: rgba(15, 23, 42, 0.5); display: flex; align-items: flex-start; justify-content: center; padding: 60px 20px; overflow-y: auto; }
</style>
