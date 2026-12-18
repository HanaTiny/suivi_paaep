<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import api from '../api/client'
import { useAuthStore } from '../stores/auth'

const props = defineProps({
  parcelleId: { type: Number, required: true },
  circuit: { type: String, default: '' },
})
const auth = useAuthStore()
const emit = defineEmits(['stats', 'transition'])

const etapes = ref([])
const expanded = ref({})
const error = ref('')
const transitioning = ref(false)

const page = ref(1)
const perPage = 6
const totalPages = computed(() => Math.max(1, Math.ceil(etapes.value.length / perPage)))
const paginatedEtapes = computed(() => etapes.value.slice((page.value - 1) * perPage, page.value * perPage))
const rangeStart = computed(() => (etapes.value.length ? (page.value - 1) * perPage + 1 : 0))
const rangeEnd = computed(() => Math.min(page.value * perPage, etapes.value.length))
watch(totalPages, (t) => { if (page.value > t) page.value = t })
function goPage(p) { page.value = Math.min(Math.max(1, p), totalPages.value) }

const STATUTS = [
  { value: 'termine', label: 'Terminé' },
  { value: 'en_cours', label: 'En cours' },
  { value: 'bloque', label: 'Bloqué' },
  { value: 'a_verifier', label: 'À vérifier' },
  { value: 'abandonne', label: 'Abandonné' },
  { value: 'a_initier', label: 'À initier' },
]
const STATUT_BADGE = { a_initier: 'gray', en_cours: 'blue', termine: 'green', bloque: 'red', a_verifier: 'orange', abandonne: 'gray' }
const hasDpePhase = computed(() => etapes.value.some((e) => e.circuit === 'AFF'))

async function load() {
  if (!props.parcelleId) return
  const { data } = await api.get(`/api/parcelles/${props.parcelleId}/etapes`)
  etapes.value = data
  emitStats()
}

function emitStats() {
  const list = etapes.value
  const total = list.length
  const termines = list.filter((e) => e.statut === 'termine').length
  const pct = total ? Math.round((1000 * termines) / total) / 10 : 0
  const courant = list.find((e) => e.statut !== 'termine' && e.statut !== 'abandonne') || list[list.length - 1]
  const etape_actuelle = courant ? (courant.code ? courant.code + ' ' : '') + courant.libelle : ''
  emit('stats', { etape_actuelle, pct_avancement: pct })
}

function toggle(e) {
  expanded.value = { ...expanded.value, [e.id]: !expanded.value[e.id] }
}

async function saveEtape(e) {
  error.value = ''
  try {
    await api.put(`/api/parcelle-etapes/${e.id}`, {
      statut: e.statut,
      responsable: e.responsable || null,
      date_prevue: e.date_prevue || null,
      date_realisation: e.date_realisation || null,
      commentaire: e.commentaire || null,
      champ1: e.champ1 || null,
      champ2: e.champ2 || null,
    })
    await load()
  } catch (err) {
    error.value = err.response?.data?.detail || "Erreur lors de l'enregistrement"
  }
}

async function addSous(e) {
  const libelle = prompt('Libellé de la sous-action ?')
  if (!libelle) return
  await api.post(`/api/parcelles/${props.parcelleId}/etapes`, { parent_id: e.id, libelle })
  expanded.value = { ...expanded.value, [e.id]: true }
  await load()
}

async function addEtape() {
  const libelle = prompt('Libellé de l’étape / action ?')
  if (!libelle) return
  await api.post(`/api/parcelles/${props.parcelleId}/etapes`, { libelle })
  await load()
}

async function del(e) {
  if (!confirm(`Supprimer "${e.libelle}" ?`)) return
  await api.delete(`/api/parcelle-etapes/${e.id}`)
  await load()
}

async function regenerer() {
  if (!confirm('Regénérer les étapes depuis le circuit du statut ? Les étapes actuelles seront remplacées.')) return
  error.value = ''
  try {
    await api.post(`/api/parcelles/${props.parcelleId}/etapes/generer`)
    expanded.value = {}
    await load()
  } catch (err) {
    error.value = err.response?.data?.detail || 'Erreur lors de la génération'
  }
}

async function passerDpe() {
  if (!confirm('Passer ce dossier au circuit DPE (affectation) ? Les étapes DPE seront ajoutées à la suite des étapes d\'expropriation.')) return
  error.value = ''
  transitioning.value = true
  try {
    await api.post(`/api/parcelles/${props.parcelleId}/etapes/passer-dpe`)
    expanded.value = {}
    await load()
    const { data } = await api.get(`/api/parcelles/${props.parcelleId}`)
    emit('transition', { circuit: data.circuit, statut_juridique: data.statut_juridique })
  } catch (err) {
    error.value = err.response?.data?.detail || 'Erreur lors du passage au dossier DPE'
  } finally {
    transitioning.value = false
  }
}

watch(() => props.parcelleId, load)
onMounted(load)
</script>

<template>
  <div class="parcelle-etapes">
    <div class="page-head">
      <div style="display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap">
        <h3 style="margin: 0">Étapes de la parcelle</h3>
        <span class="sub">Selon la procédure du statut foncier — circuit {{ circuit || '—' }} · étape/action avec sous-actions</span>
      </div>
      <div class="row-actions">
        <button
          v-if="auth.isEditor && circuit === 'EXP' && !hasDpePhase"
          class="btn warning small"
          :disabled="transitioning"
          @click="passerDpe"
          title="Clôturer l'expropriation et ouvrir le dossier DPE"
        >{{ transitioning ? 'Passage...' : 'Passer au dossier DPE' }}</button>
        <button v-if="auth.isEditor && circuit" class="btn secondary small" @click="regenerer" title="Régénérer depuis le circuit">Regénérer</button>
        <button v-if="auth.isEditor" class="btn secondary small" @click="addEtape">+ Étape</button>
      </div>
    </div>
    <div v-if="error" class="error" style="margin-bottom: 8px">{{ error }}</div>

    <table class="table-hover">
      <thead>
        <tr>
          <th style="width: 40px"></th>
          <th style="min-width: 220px">Étape / Action</th>
          <th style="width: 150px">Statut</th>
          <th style="width: 140px">Date début</th>
          <th style="width: 140px">Date fin</th>
          <th style="min-width: 140px">Responsable</th>
          <th class="actions-col"></th>
        </tr>
      </thead>
      <tbody>
        <template v-for="e in paginatedEtapes" :key="e.id">
          <tr>
            <td>
              <button v-if="e.nb_sous_actions" class="chev" :class="{ open: expanded[e.id] }" @click="toggle(e)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6l6 6-6 6" /></svg>
              </button>
              <span v-else class="chev-void"></span>
            </td>
            <td>
              <span v-if="e.circuit" class="badge gray" style="margin-right: 6px">{{ e.circuit }}</span>
              <span v-if="e.code" class="ref" style="margin-right: 6px">{{ e.code }}</span>
              <span class="strong">{{ e.libelle }}</span>
              <span v-if="e.nb_sous_actions" class="sous-count">{{ e.nb_terminees }}/{{ e.nb_sous_actions }} sous-action(s)</span>
            </td>
            <td>
              <select v-model="e.statut" :disabled="!auth.isEditor" :class="{ 'warn-field': e.statut === 'a_initier' }">
                <option v-for="s in STATUTS" :key="s.value" :value="s.value">{{ s.label }}</option>
              </select>
            </td>
            <td><input type="date" v-model="e.date_prevue" :disabled="!auth.isEditor" :class="{ 'warn-field': !e.date_prevue }" /></td>
            <td><input type="date" v-model="e.date_realisation" :disabled="!auth.isEditor" :class="{ 'warn-field': !e.date_realisation }" /></td>
            <td><input v-model="e.responsable" :disabled="!auth.isEditor" :class="{ 'warn-field': !e.responsable }" /></td>
            <td class="actions-col">
              <div class="row-actions" v-if="auth.isEditor">
                <button class="icon-btn" title="Ajouter une sous-action" @click="addSous(e)">+</button>
                <button class="icon-btn success" title="Enregistrer" @click="saveEtape(e)">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5" /></svg>
                </button>
                <button class="icon-btn danger" title="Supprimer" @click="del(e)">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" /><path d="M10 11v6M14 11v6" /></svg>
                </button>
              </div>
            </td>
          </tr>
          <tr v-for="c in e.sous_actions" :key="c.id" class="sous-row" v-show="expanded[e.id]">
            <td><span class="tree-line"></span></td>
            <td>
              <span class="sous-marker">↳</span> {{ c.libelle }}
              <div v-if="c.champ1_label || c.champ2_label" class="sous-fields">
                <label v-if="c.champ1_label" class="sous-field">
                  <span>{{ c.champ1_label }}</span>
                  <textarea v-if="c.champ1_type === 'textarea'" rows="2" v-model="c.champ1" :disabled="!auth.isEditor"></textarea>
                  <input v-else-if="c.champ1_type === 'date'" type="date" v-model="c.champ1" :disabled="!auth.isEditor" />
                  <input v-else v-model="c.champ1" :disabled="!auth.isEditor" />
                </label>
                <label v-if="c.champ2_label" class="sous-field">
                  <span>{{ c.champ2_label }}</span>
                  <textarea v-if="c.champ2_type === 'textarea'" rows="2" v-model="c.champ2" :disabled="!auth.isEditor"></textarea>
                  <input v-else-if="c.champ2_type === 'date'" type="date" v-model="c.champ2" :disabled="!auth.isEditor" />
                  <input v-else v-model="c.champ2" :disabled="!auth.isEditor" />
                </label>
              </div>
            </td>
            <td>
              <select v-model="c.statut" :disabled="!auth.isEditor" :class="{ 'warn-field': c.statut === 'a_initier' }">
                <option v-for="s in STATUTS" :key="s.value" :value="s.value">{{ s.label }}</option>
              </select>
            </td>
            <td><input type="date" v-model="c.date_prevue" :disabled="!auth.isEditor" :class="{ 'warn-field': !c.date_prevue }" /></td>
            <td><input type="date" v-model="c.date_realisation" :disabled="!auth.isEditor" :class="{ 'warn-field': !c.date_realisation }" /></td>
            <td><input v-model="c.responsable" :disabled="!auth.isEditor" :class="{ 'warn-field': !c.responsable }" /></td>
            <td class="actions-col">
              <div class="row-actions" v-if="auth.isEditor">
                <button class="icon-btn success" title="Enregistrer" @click="saveEtape(c)">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5" /></svg>
                </button>
                <button class="icon-btn danger" title="Supprimer" @click="del(c)">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" /><path d="M10 11v6M14 11v6" /></svg>
                </button>
              </div>
            </td>
          </tr>
        </template>
        <tr v-if="!etapes.length">
          <td colspan="7" class="muted">Aucune étape. Le tableau est généré automatiquement à l’enregistrement du statut juridique.</td>
        </tr>
      </tbody>
    </table>

    <div v-if="etapes.length > perPage" class="pagination no-print">
      <span class="muted">Affichage {{ rangeStart }}–{{ rangeEnd }} sur {{ etapes.length }}</span>
      <div class="pager">
        <button class="icon-btn" :disabled="page === 1" @click="goPage(page - 1)">‹</button>
        <button v-for="p in totalPages" :key="p" class="page-btn" :class="{ active: p === page }" @click="goPage(p)">{{ p }}</button>
        <button class="icon-btn" :disabled="page === totalPages" @click="goPage(page + 1)">›</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.parcelle-etapes { grid-column: 1 / -1; border-top: 1px solid var(--border); margin-top: 10px; padding-top: 12px; }
.chev { border: none; background: transparent; cursor: pointer; padding: 2px; color: var(--muted); transition: transform .15s; }
.chev.open { transform: rotate(90deg); }
.chev-void { display: inline-block; width: 18px; }
.sous-count { margin-left: 8px; font-size: 11.5px; color: var(--muted); }
.sous-row td { background: var(--surface-2); font-size: 12.5px; }
.sous-marker { color: var(--muted); margin-right: 4px; }
.tree-line { display: inline-block; width: 24px; }
.sous-fields { display: flex; flex-wrap: wrap; gap: 8px 14px; margin-top: 5px; }
.sous-field { display: flex; align-items: flex-start; gap: 5px; font-size: 11.5px; color: var(--muted); font-weight: 500; }
.sous-field > span { padding-top: 5px; }
.sous-field input { padding: 3px 6px; font-size: 12px; max-width: 170px; }
.sous-field textarea { padding: 3px 6px; font-size: 12px; min-width: 220px; min-height: 42px; }
.warn-field { border-color: var(--warning) !important; box-shadow: 0 0 0 1px var(--warning); }
</style>
