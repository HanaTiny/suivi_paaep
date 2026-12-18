<script setup>
import { onMounted, reactive, ref, watch } from 'vue'
import api from '../api/client'
import { useAuthStore } from '../stores/auth'

const props = defineProps({ daoId: { type: Number, required: true } })
const auth = useAuthStore()

const etapes = ref([])
const resumeEtapes = ref(null)
const expanded = ref({})

const STATUTS_E = [
  { value: 'a_initier', label: 'À initier', badge: 'gray' },
  { value: 'en_cours', label: 'En cours', badge: 'blue' },
  { value: 'bloque', label: 'Bloqué', badge: 'red' },
  { value: 'termine', label: 'Terminé', badge: 'green' },
]
const PRIORITES_E = ['Critique', 'Haute', 'Normale']
const VOLETS = ['Foncier', 'Technique/E&S', 'Accompagnement social', 'Engagement citoyen', 'Concertation institutionnelle', 'Pilotage mission']

const statutELabel = (v) => STATUTS_E.find((s) => s.value === v)?.label || v || '-'
const statutEBadge = (v) => STATUTS_E.find((s) => s.value === v)?.badge || 'gray'
const prioriteBadge = (p) => (p === 'Critique' ? 'red' : p === 'Haute' ? 'orange' : 'gray')
const prioriteRowClass = (p) => (p === 'Critique' ? 'row-critique' : p === 'Haute' ? 'row-haute' : '')
const fmtDate = (d) => (d ? new Date(d).toLocaleDateString('fr-FR') : '—')

const EMPTY = {
  code: '', libelle: '', volet: '', resultat_attendu: '', responsable: '',
  priorite: 'Normale', statut: 'a_initier', situation: '', observations: '',
  date_echeance: '', date_realisation: '',
}

const showModal = ref(false)
const modalMode = ref('edit') // 'edit' | 'new_etape' | 'new_sous'
const parentEtape = ref(null)
const targetId = ref(null)
const draft = reactive({ ...EMPTY })
const error = ref('')

function toggle(e) {
  expanded.value = { ...expanded.value, [e.id]: !expanded.value[e.id] }
}

async function loadEtapes() {
  if (!props.daoId) return
  const [e, r] = await Promise.all([
    api.get(`/api/daos/${props.daoId}/etapes`),
    api.get(`/api/daos/${props.daoId}/etapes/resume`),
  ])
  etapes.value = e.data
  resumeEtapes.value = r.data
}

function openNewEtape() {
  modalMode.value = 'new_etape'
  parentEtape.value = null
  targetId.value = null
  Object.assign(draft, EMPTY)
  error.value = ''
  showModal.value = true
}

function openNewSous(etape) {
  modalMode.value = 'new_sous'
  parentEtape.value = etape
  targetId.value = null
  Object.assign(draft, EMPTY)
  error.value = ''
  showModal.value = true
}

function openEdit(item) {
  modalMode.value = 'edit'
  parentEtape.value = null
  targetId.value = item.id
  Object.assign(draft, EMPTY, {
    code: item.code || '',
    libelle: item.libelle || '',
    volet: item.volet || '',
    resultat_attendu: item.resultat_attendu || '',
    responsable: item.responsable || '',
    priorite: item.priorite || 'Normale',
    statut: item.statut || 'a_initier',
    situation: item.situation || '',
    observations: item.observations || '',
    date_echeance: item.date_echeance || '',
    date_realisation: item.date_realisation || '',
  })
  error.value = ''
  showModal.value = true
}

function closeModal() {
  showModal.value = false
}

async function saveModal() {
  if (!draft.libelle) {
    error.value = 'Le libellé est obligatoire'
    return
  }
  const payload = { ...draft }
  Object.keys(payload).forEach((k) => { if (payload[k] === '') payload[k] = null })
  try {
    if (modalMode.value === 'edit') {
      await api.put(`/api/etapes-dao/${targetId.value}`, payload)
    } else {
      if (modalMode.value === 'new_sous' && parentEtape.value) {
        payload.parent_id = parentEtape.value.id
        expanded.value = { ...expanded.value, [parentEtape.value.id]: true }
      }
      await api.post(`/api/daos/${props.daoId}/etapes`, payload)
    }
    showModal.value = false
    await loadEtapes()
  } catch (e) {
    error.value = e.response?.data?.detail || "Erreur lors de l'enregistrement"
  }
}

async function delEtape(item) {
  if (!confirm(`Supprimer "${item.libelle}" ?`)) return
  await api.delete(`/api/etapes-dao/${item.id}`)
  await loadEtapes()
}

watch(() => props.daoId, () => loadEtapes())
onMounted(loadEtapes)
</script>

<template>
  <div class="card">
    <div class="page-head banner-head">
      <div>
        <h2 style="margin: 0">Étapes / Actions</h2>
        <div class="sub">Suivi indépendant du statut des PAP — étape/action avec sous-actions</div>
      </div>
      <button v-if="auth.isEditor" class="btn secondary small" @click="openNewEtape">+ Nouvelle étape</button>
    </div>

    <div v-if="resumeEtapes" class="etape-kpis">
      <div class="etape-kpi">
        <div class="value">{{ resumeEtapes.total }}</div>
        <div class="label">Étapes / actions</div>
      </div>
      <div class="etape-kpi">
        <div class="value">{{ resumeEtapes.pct_avancement }}%</div>
        <div class="label">Avancement</div>
        <div class="progress" style="margin-top: 6px"><span :style="{ width: resumeEtapes.pct_avancement + '%' }"></span></div>
      </div>
      <div class="etape-kpi danger">
        <div class="value">{{ resumeEtapes.critiques_ouvertes }}</div>
        <div class="label">Critiques ouvertes</div>
      </div>
      <div class="etape-kpi">
        <div class="value">{{ Object.keys(resumeEtapes.par_statut).length }}</div>
        <div class="label">Statuts utilisés</div>
      </div>
    </div>

    <div class="table-scroll">
      <table class="etapes-table">
        <thead>
          <tr>
            <th style="width: 54px"></th>
            <th style="min-width: 240px">Étape / Action</th>
            <th style="min-width: 150px">Volet / Responsable</th>
            <th style="width: 130px">Priorité / Statut</th>
            <th style="width: 130px">Date début / Date fin</th>
            <th style="min-width: 170px">Situation</th>
            <th style="min-width: 170px">Observations</th>
            <th style="width: 110px">Avancement</th>
            <th class="actions-col"></th>
          </tr>
        </thead>
        <tbody>
          <template v-for="e in etapes" :key="e.id">
            <tr class="etape-row" :class="prioriteRowClass(e.priorite)">
              <td>
                <div class="etape-code">
                  <button
                    v-if="e.nb_sous_actions"
                    class="chev"
                    :class="{ open: expanded[e.id] }"
                    :title="expanded[e.id] ? 'Masquer les sous-actions' : 'Afficher les sous-actions'"
                    @click="toggle(e)"
                  >
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6l6 6-6 6" /></svg>
                  </button>
                  <span v-else class="chev-void"></span>
                  <span v-if="e.code" class="ref">{{ e.code }}</span>
                </div>
              </td>
              <td>
                <span class="strong">{{ e.libelle }}</span>
                <span v-if="e.nb_sous_actions" class="sous-count">{{ e.nb_terminees }}/{{ e.nb_sous_actions }} sous-action(s)</span>
              </td>
              <td>
                <div>{{ e.volet || '—' }}</div>
                <div class="cell-sub">{{ e.responsable || '—' }}</div>
              </td>
              <td>
                <div class="cell-stack">
                  <span class="badge" :class="prioriteBadge(e.priorite)">{{ e.priorite }}</span>
                  <span class="badge" :class="statutEBadge(e.statut)">{{ statutELabel(e.statut) }}</span>
                </div>
              </td>
              <td>
                <div>{{ fmtDate(e.date_echeance) }}</div>
                <div class="cell-sub">{{ fmtDate(e.date_realisation) }}</div>
              </td>
              <td><div class="clamp-2">{{ e.situation || '—' }}</div></td>
              <td><div class="clamp-2">{{ e.observations || '—' }}</div></td>
              <td>
                <template v-if="e.nb_sous_actions">
                  <div class="progress" :title="e.pct_avancement + '%'"><span :style="{ width: e.pct_avancement + '%' }"></span></div>
                </template>
                <span v-else class="muted">—</span>
              </td>
              <td class="actions-col">
                <div class="row-actions" v-if="auth.isEditor">
                  <button class="icon-btn" title="Ajouter une sous-action" @click="openNewSous(e)">+</button>
                  <button class="icon-btn warning" title="Modifier la ligne" @click="openEdit(e)">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9" /><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z" /></svg>
                  </button>
                  <button class="icon-btn danger" title="Supprimer" @click="delEtape(e)">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" /><path d="M10 11v6M14 11v6" /></svg>
                  </button>
                </div>
              </td>
            </tr>

            <tr v-for="c in e.sous_actions" :key="c.id" class="sous-row" v-show="expanded[e.id]">
              <td><span class="tree-line"></span></td>
              <td>
                <span class="sous-marker">↳</span>
                <span>{{ c.libelle }}</span>
              </td>
              <td>
                <div class="muted">Sous-action</div>
                <div class="cell-sub">{{ c.responsable || '—' }}</div>
              </td>
              <td>
                <div class="cell-stack">
                  <span class="badge" :class="prioriteBadge(c.priorite)">{{ c.priorite }}</span>
                  <span class="badge" :class="statutEBadge(c.statut)">{{ statutELabel(c.statut) }}</span>
                </div>
              </td>
              <td>
                <div>{{ fmtDate(c.date_echeance) }}</div>
                <div class="cell-sub">{{ fmtDate(c.date_realisation) }}</div>
              </td>
              <td><div class="clamp-2">{{ c.situation || '—' }}</div></td>
              <td><div class="clamp-2">{{ c.observations || '—' }}</div></td>
              <td class="muted">—</td>
              <td class="actions-col">
                <div class="row-actions" v-if="auth.isEditor">
                  <button class="icon-btn warning" title="Modifier la ligne" @click="openEdit(c)">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9" /><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z" /></svg>
                  </button>
                  <button class="icon-btn danger" title="Supprimer" @click="delEtape(c)">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" /><path d="M10 11v6M14 11v6" /></svg>
                  </button>
                </div>
              </td>
            </tr>
          </template>
          <tr v-if="!etapes.length">
            <td colspan="9" class="empty-state">Aucune étape. Cliquez sur « + Nouvelle étape ».</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="showModal" class="modal-overlay" @click.self="closeModal">
      <div class="modal modal-lg">
        <div class="modal-head">
          <h3>
            <template v-if="modalMode === 'edit'">Modifier la ligne</template>
            <template v-else-if="modalMode === 'new_sous'">Nouvelle sous-action</template>
            <template v-else>Nouvelle étape / action</template>
          </h3>
          <button class="icon-btn" @click="closeModal" title="Fermer">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12" /></svg>
          </button>
        </div>
        <div class="modal-body">
          <div v-if="error" class="error">{{ error }}</div>
          <div v-if="modalMode === 'new_sous' && parentEtape" class="muted" style="margin-bottom: 10px">
            Rattachée à l'étape : <strong>{{ parentEtape.libelle }}</strong>
          </div>
          <div class="form-grid cols-3">
            <div class="field"><label>Code</label><input v-model="draft.code" placeholder="A01" /></div>
            <div class="field"><label>Volet</label>
              <select v-model="draft.volet"><option value="">-</option><option v-for="v in VOLETS" :key="v" :value="v">{{ v }}</option></select>
            </div>
            <div class="field"><label>Priorité</label>
              <select v-model="draft.priorite"><option v-for="p in PRIORITES_E" :key="p" :value="p">{{ p }}</option></select>
            </div>
            <div class="field full"><label>Libellé *</label><input v-model="draft.libelle" /></div>
            <div class="field"><label>Responsable</label><input v-model="draft.responsable" /></div>
            <div class="field"><label>Statut</label>
              <select v-model="draft.statut"><option v-for="s in STATUTS_E" :key="s.value" :value="s.value">{{ s.label }}</option></select>
            </div>
            <div class="field"><label>Date début</label><input type="date" v-model="draft.date_echeance" /></div>
            <div class="field"><label>Date fin</label><input type="date" v-model="draft.date_realisation" /></div>
            <div class="field full"><label>Résultat attendu</label><input v-model="draft.resultat_attendu" /></div>
            <div class="field full"><label>Situation</label><textarea rows="2" v-model="draft.situation"></textarea></div>
            <div class="field full"><label>Observations</label><textarea rows="2" v-model="draft.observations"></textarea></div>
          </div>
        </div>
        <div class="modal-foot">
          <button class="btn success" :disabled="!draft.libelle" @click="saveModal">Enregistrer</button>
          <button class="btn secondary" @click="closeModal">Annuler</button>
        </div>
      </div>
    </div>
  </div>
</template>
