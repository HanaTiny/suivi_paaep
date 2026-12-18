<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api/client'

const route = useRoute()
const id = route.params.id
const fiche = ref(null)
const loading = ref(true)

function fmtDate(d) {
  if (!d) return '-'
  return new Date(d).toLocaleDateString('fr-FR')
}
function fmtNum(v) {
  if (v == null) return '-'
  return new Intl.NumberFormat('fr-FR').format(v)
}
function doPrint() {
  window.print()
}

onMounted(async () => {
  try {
    const { data } = await api.get(`/api/sites/${id}/fiche`)
    fiche.value = data
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div v-if="loading" class="muted">Chargement...</div>
  <div v-else-if="fiche">
    <div class="page-head no-print">
      <div>
        <h1>Fiche technique</h1>
        <div class="sub">{{ fiche.site.nom }}</div>
      </div>
      <div class="row-actions">
        <router-link class="btn secondary" :to="`/sites/${id}`">Retour au site</router-link>
        <button class="btn" @click="doPrint">Imprimer / PDF</button>
      </div>
    </div>

    <div class="print-head">
      <div>
        <strong>Suivi Foncier PAAEP</strong>
        <span>Fiche technique de site - DAO &amp; Foncier AEP</span>
      </div>
      <div class="print-meta">
        {{ fiche.site.nom }}<br />
        Généré le {{ fmtDate(fiche.genere_le) }}
      </div>
    </div>

    <div class="card">
      <h2>Identité du site</h2>
      <table>
        <tbody>
          <tr><td class="muted" style="width: 220px">Réf. site</td><td><strong>{{ fiche.site.code || '-' }}</strong></td></tr>
          <tr><td class="muted">Nom</td><td><strong>{{ fiche.site.nom }}</strong></td></tr>
          <tr><td class="muted">Composante</td><td>{{ fiche.site.composante || '-' }}</td></tr>
          <tr><td class="muted">Zone</td><td>{{ fiche.site.zone || '-' }}</td></tr>
          <tr><td class="muted">Ville / Localisation</td><td>{{ fiche.site.ville_district || '-' }}</td></tr>
          <tr><td class="muted">Région</td><td>{{ fiche.site.region || '-' }}</td></tr>
          <tr><td class="muted">District</td><td>{{ fiche.site.district || '-' }}</td></tr>
          <tr><td class="muted">Commune</td><td>{{ fiche.site.commune || '-' }}</td></tr>
          <tr><td class="muted">Coordonnées GPS</td><td>{{ fiche.site.latitude ?? '-' }}, {{ fiche.site.longitude ?? '-' }}</td></tr>
          <tr><td class="muted">Enjeu foncier</td><td>{{ fiche.site.enjeu_foncier || '-' }}</td></tr>
          <tr><td class="muted">Statut PR / PRMS</td><td>{{ fiche.site.statut_pr || '-' }}</td></tr>
          <tr><td class="muted">Date besoin libération</td><td>{{ fmtDate(fiche.site.date_besoin_liberation) }}</td></tr>
          <tr><td class="muted">Date butoir</td><td>{{ fmtDate(fiche.site.date_butoir) }}</td></tr>
          <tr><td class="muted">Avancement</td><td><strong>{{ fiche.site.avancement_pct }}%</strong></td></tr>
          <tr><td class="muted">Observations</td><td>{{ fiche.site.observations || '-' }}</td></tr>
        </tbody>
      </table>
    </div>

    <div class="card">
      <h2>DAO liés</h2>
      <table>
        <thead><tr><th>N°</th><th>Intitulé</th><th>Lot</th></tr></thead>
        <tbody>
          <tr v-for="d in fiche.daos" :key="d.id"><td>{{ d.numero }}</td><td>{{ d.intitule }}</td><td>{{ d.lot || '-' }}</td></tr>
          <tr v-if="!fiche.daos.length"><td colspan="3" class="muted">Aucun DAO</td></tr>
        </tbody>
      </table>
    </div>

    <div class="card">
      <h2>Procédure et avancement des étapes</h2>
      <table>
        <thead><tr><th>#</th><th>Étape</th><th>Statut</th><th>Date début</th><th>Date fin</th></tr></thead>
        <tbody>
          <tr v-for="e in fiche.etapes" :key="e.ordre">
            <td>{{ e.ordre }}</td>
            <td>{{ e.libelle }}</td>
            <td>{{ e.statut }}</td>
            <td>{{ fmtDate(e.date_prevue) }}</td>
            <td>{{ fmtDate(e.date_realisation) }}</td>
          </tr>
          <tr v-if="!fiche.etapes.length"><td colspan="5" class="muted">Aucune étape</td></tr>
        </tbody>
      </table>
    </div>

    <div class="card">
      <h2>Parcelles ({{ fiche.parcelles.length }})</h2>
      <table>
        <thead>
          <tr><th>Réf.</th><th>EP N°</th><th>Propriétaire</th><th>Statut juridique</th><th>Circuit</th><th>Étape</th><th>Projet m²</th><th>Libération</th></tr>
        </thead>
        <tbody>
          <tr v-for="(p, i) in fiche.parcelles" :key="i">
            <td>{{ p.code_parcelle || '-' }}</td>
            <td>{{ p.numero_ep }}</td>
            <td>{{ p.proprietaire }}</td>
            <td>{{ p.statut_juridique || '-' }}</td>
            <td>{{ p.circuit || '-' }}</td>
            <td>{{ p.etape_actuelle || '-' }}</td>
            <td>{{ fmtNum(p.superficie_projet_m2 ?? p.surface_emprise_m2) }}</td>
            <td>{{ fmtDate(p.date_liberation_effective) }}</td>
          </tr>
          <tr v-if="!fiche.parcelles.length"><td colspan="8" class="muted">Aucune parcelle</td></tr>
        </tbody>
      </table>
    </div>

    <div class="card">
      <h2>PAP ({{ (fiche.paps || []).length }})</h2>
      <table>
        <thead><tr><th>Réf.</th><th>Nom / raison sociale</th><th>Parcelle</th><th>Qualité</th><th>NES 5</th><th>Vulnérable</th><th>Total (Ar)</th><th>Paiement</th><th>Plainte</th></tr></thead>
        <tbody>
          <tr v-for="(p, i) in fiche.paps" :key="i">
            <td>{{ p.code_pap || '-' }}</td>
            <td>{{ p.nom }}</td>
            <td>{{ p.parcelle || '-' }}</td>
            <td>{{ p.qualite || '-' }}</td>
            <td>{{ p.categorie_nes5 || '-' }}</td>
            <td>{{ p.vulnerable || '-' }}</td>
            <td>{{ fmtNum(p.total) }}</td>
            <td>{{ fmtDate(p.paiement_effectif) }}</td>
            <td>{{ p.statut_plainte || '-' }}</td>
          </tr>
          <tr v-if="!(fiche.paps || []).length"><td colspan="9" class="muted">Aucune PAP</td></tr>
        </tbody>
      </table>
    </div>

    <div class="two-col">
      <div class="card">
        <h2>Recensement / CEL</h2>
        <table>
          <thead><tr><th>Recensement</th><th>Bornage</th><th>Dernière mission</th></tr></thead>
          <tbody>
            <tr v-for="(r, i) in fiche.recensements" :key="i">
              <td>{{ r.statut_recensement }}</td>
              <td>{{ r.statut_bornage }}</td>
              <td>{{ fmtDate(r.date_derniere_mission) }}</td>
            </tr>
            <tr v-if="!fiche.recensements.length"><td colspan="3" class="muted">Aucun recensement</td></tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <h2>Alertes</h2>
        <table>
          <thead><tr><th>Étape</th><th>Type</th><th>Date prévue</th></tr></thead>
          <tbody>
            <tr v-for="a in fiche.alertes" :key="a.etape_id">
              <td>{{ a.etape }}</td>
              <td>{{ a.type_alerte }}</td>
              <td>{{ fmtDate(a.date_prevue) }}</td>
            </tr>
            <tr v-if="!fiche.alertes.length"><td colspan="3" class="muted">Aucune alerte</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h2>Plaintes / MGP</h2>
      <table>
        <thead><tr><th>Objet</th><th>Plaignant</th><th>Date dépôt</th><th>Statut</th></tr></thead>
        <tbody>
          <tr v-for="(p, i) in fiche.plaintes" :key="i">
            <td>{{ p.objet }}</td>
            <td>{{ p.plaignant }}</td>
            <td>{{ fmtDate(p.date_depot) }}</td>
            <td>{{ p.statut_traitement }}</td>
          </tr>
          <tr v-if="!fiche.plaintes.length"><td colspan="4" class="muted">Aucune plainte</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
