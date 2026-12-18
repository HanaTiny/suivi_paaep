<script setup>
import { onMounted, ref } from 'vue'
import api from '../api/client'

const dateRef = ref(new Date().toISOString().slice(0, 10))
const data = ref(null)
const loading = ref(false)

function fmtDate(d) {
  if (!d) return '-'
  return new Date(d).toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric' })
}
function fmtMoney(v) {
  return new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 1 }).format(v || 0) + ' M$'
}

async function load() {
  loading.value = true
  try {
    const { data: d } = await api.get('/api/rapport-hebdo', { params: { date: dateRef.value } })
    data.value = d
  } finally {
    loading.value = false
  }
}

function doPrint() {
  window.print()
}

onMounted(load)
</script>

<template>
  <div>
    <div class="page-head no-print">
      <div>
        <h1>Rapport hebdomadaire</h1>
        <div class="sub">Statistiques par DAO - jalons réalisés, avancement et alertes</div>
      </div>
      <div class="row-actions">
        <div class="field" style="min-width: 170px">
          <label>Semaine du</label>
          <input type="date" v-model="dateRef" @change="load" />
        </div>
        <button class="btn" @click="doPrint">Imprimer / PDF</button>
      </div>
    </div>

    <div v-if="loading" class="muted">Chargement...</div>
    <template v-else-if="data">
      <div class="print-head">
        <div>
          <strong>Suivi Foncier PAAEP</strong>
          <span>Rapport hebdomadaire - DAO &amp; Foncier AEP</span>
        </div>
        <div class="print-meta">
          Semaine du {{ fmtDate(data.semaine.debut) }} au {{ fmtDate(data.semaine.fin) }}<br />
          Généré le {{ fmtDate(data.genere_le || dateRef) }}
        </div>
      </div>

      <div class="kpi-grid">
        <div class="kpi"><div><div class="value">{{ data.totaux.nb_daos }}</div><div class="label">DAO</div></div></div>
        <div class="kpi"><div><div class="value">{{ data.totaux.nb_sites }}</div><div class="label">Sites</div></div></div>
        <div class="kpi gold"><div><div class="value">{{ fmtMoney(data.totaux.montant_total_usd) }}</div><div class="label">Montant total (M$)</div></div></div>
        <div class="kpi success"><div><div class="value">{{ data.totaux.jalons_realises }}</div><div class="label">Jalons réalisés</div></div></div>
        <div class="kpi danger"><div><div class="value">{{ data.totaux.alertes }}</div><div class="label">Alertes</div></div></div>
      </div>

      <div class="card">
        <h2>Statistiques par DAO</h2>
        <table>
          <thead>
            <tr>
              <th>N&deg;</th><th>Intitulé</th><th>Zone</th><th>Montant</th><th>Sites</th>
              <th>Avancement</th><th>Jalons réalisés</th><th>Prévus</th><th>&Delta;</th><th>Alertes</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="d in data.par_dao" :key="d.id">
              <td>{{ d.numero }}</td>
              <td>{{ d.intitule }}</td>
              <td>{{ d.zone || '-' }}</td>
              <td>{{ fmtMoney(d.montant_usd) }}</td>
              <td>{{ d.nb_sites }}</td>
              <td>{{ d.avancement_moyen }}%</td>
              <td>{{ d.jalons_realises }}</td>
              <td>{{ d.jalons_prevus }}</td>
              <td>
                <span v-if="d.delta_jalons > 0" style="color: var(--success)">+{{ d.delta_jalons }}</span>
                <span v-else-if="d.delta_jalons < 0" style="color: var(--danger)">{{ d.delta_jalons }}</span>
                <span v-else class="muted">0</span>
              </td>
              <td><span v-if="d.alertes" class="badge red">{{ d.alertes }}</span><span v-else class="muted">-</span></td>
            </tr>
            <tr v-if="!data.par_dao.length"><td colspan="10" class="muted">Aucun DAO</td></tr>
          </tbody>
          <tfoot>
            <tr>
              <td colspan="3"><strong>Total</strong></td>
              <td><strong>{{ fmtMoney(data.totaux.montant_total_usd) }}</strong></td>
              <td><strong>{{ data.totaux.nb_sites }}</strong></td>
              <td></td>
              <td><strong>{{ data.totaux.jalons_realises }}</strong></td>
              <td><strong>{{ data.totaux.jalons_prevus }}</strong></td>
              <td></td>
              <td><strong>{{ data.totaux.alertes }}</strong></td>
            </tr>
          </tfoot>
        </table>
        <div class="muted" style="margin-top: 10px; font-size: 12px">
          &Delta; = variation des jalons réalisés par rapport à la semaine précédente
          ({{ fmtDate(data.semaine_precedente.debut) }} - {{ fmtDate(data.semaine_precedente.fin) }}).
        </div>
      </div>

      <div class="card">
        <h2>Jalons réalisés dans la semaine ({{ data.jalons_realises.length }})</h2>
        <table>
          <thead><tr><th>Date</th><th>Site</th><th>Étape</th><th>Statut</th></tr></thead>
          <tbody>
            <tr v-for="j in data.jalons_realises" :key="j.id">
              <td>{{ fmtDate(j.date_realisation) }}</td>
              <td>{{ j.site }}</td>
              <td>{{ j.etape }}</td>
              <td>{{ j.statut }}</td>
            </tr>
            <tr v-if="!data.jalons_realises.length"><td colspan="4" class="muted">Aucun jalon réalisé cette semaine</td></tr>
          </tbody>
        </table>
      </div>
    </template>
  </div>
</template>
