<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import L from 'leaflet'
import api from '../api/client'

const mapEl = ref(null)
const regions = ref([])
const regionId = ref('')
const enjeu = ref('')
const loading = ref(false)
const showRegions = ref(true)
const showDistricts = ref(false)

let map
let sitesLayer
let regionsLayer
let districtsLayer

const ENJEUX = ['Élevé', 'Moyen à élevé', 'Moyen', 'Faible à moyen', 'Faible']
const COLORS = {
  'Élevé': '#d64545',
  'Moyen à élevé': '#ed9b40',
  'Moyen': '#eab308',
  'Faible à moyen': '#38bdf8',
  'Faible': '#4f8a5b',
}
const color = (s) => COLORS[s] || '#9aa1ab'

async function loadSites() {
  loading.value = true
  try {
    const params = {}
    if (regionId.value) params.region_id = regionId.value
    if (enjeu.value) params.enjeu_foncier = enjeu.value
    const { data } = await api.get('/api/sites/geojson', { params })
    sitesLayer.clearLayers()
    data.features.forEach((f) => {
      const [lon, lat] = f.geometry.coordinates
      const p = f.properties
      const m = L.circleMarker([lat, lon], {
        radius: 8,
        color: '#fff',
        weight: 2,
        fillColor: color(p.enjeu_foncier),
        fillOpacity: 0.9,
      })
      m.bindPopup(
        `<strong>${p.nom}</strong><br/>` +
          `Enjeu : ${p.enjeu_foncier || '-'}<br/>` +
          `Zone : ${p.zone || '-'}<br/>` +
          `Avancement : ${p.avancement_pct}%` +
          (p.nb_alertes ? `<br/><span style="color:#dc2626">${p.nb_alertes} alerte(s)</span>` : '') +
          `<br/><a href="#/sites/${p.id}">Ouvrir la fiche site</a>`
      )
      m.addTo(sitesLayer)
    })
  } finally {
    loading.value = false
  }
}

async function loadRegions() {
  const { data } = await api.get('/api/carte/regions')
  regionsLayer.clearLayers()
  data.features.forEach((f) => {
    const [lon, lat] = f.geometry.coordinates
    L.circleMarker([lat, lon], { radius: 6, color: '#334155', fillColor: '#fff', fillOpacity: 1 })
      .bindTooltip(`Region : ${f.properties.nom}`)
      .addTo(regionsLayer)
  })
}

async function loadDistricts() {
  const { data } = await api.get('/api/carte/districts')
  districtsLayer.clearLayers()
  data.features.forEach((f) => {
    const [lon, lat] = f.geometry.coordinates
    L.circleMarker([lat, lon], { radius: 4, color: '#b08968', fillColor: '#f4ece2', fillOpacity: 1 })
      .bindTooltip(`District : ${f.properties.nom}`)
      .addTo(districtsLayer)
  })
}

function toggleRegions() {
  if (showRegions.value) map.addLayer(regionsLayer)
  else map.removeLayer(regionsLayer)
}
function toggleDistricts() {
  if (showDistricts.value) map.addLayer(districtsLayer)
  else map.removeLayer(districtsLayer)
}

onMounted(async () => {
  map = L.map(mapEl.value, { zoomControl: true }).setView([-18.9, 46.9], 6)
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; OpenStreetMap',
  }).addTo(map)

  sitesLayer = L.layerGroup().addTo(map)
  regionsLayer = L.layerGroup().addTo(map)
  districtsLayer = L.layerGroup()

  const { data } = await api.get('/api/regions')
  regions.value = data
  await Promise.all([loadSites(), loadRegions(), loadDistricts()])
})

onBeforeUnmount(() => {
  if (map) map.remove()
})
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>Cartographie d'intervention</h1>
        <div class="sub">Localisation des sites, enjeu foncier et alertes - Madagascar</div>
      </div>
    </div>

    <div class="card">
      <div class="filters">
        <div class="field">
          <label>Region</label>
          <select v-model="regionId" @change="loadSites">
            <option value="">Toutes</option>
            <option v-for="r in regions" :key="r.id" :value="r.id">{{ r.nom }}</option>
          </select>
        </div>
        <div class="field">
          <label>Enjeu foncier</label>
          <select v-model="enjeu" @change="loadSites">
            <option value="">Tous</option>
            <option v-for="s in ENJEUX" :key="s" :value="s">{{ s }}</option>
          </select>
        </div>
        <div class="field">
          <label>Couches</label>
          <div>
            <label style="display: inline-flex; gap: 4px; margin-right: 10px">
              <input type="checkbox" v-model="showRegions" @change="toggleRegions" /> Regions
            </label>
            <label style="display: inline-flex; gap: 4px">
              <input type="checkbox" v-model="showDistricts" @change="toggleDistricts" /> Districts
            </label>
          </div>
        </div>
        <button class="btn secondary" @click="loadSites">Actualiser</button>
      </div>
      <div v-if="loading" class="muted" style="margin-bottom: 8px">Chargement des sites...</div>
      <div class="map-wrap"><div ref="mapEl" style="height: 100%"></div></div>
      <div class="legend">
        <span v-for="(c, k) in COLORS" :key="k">
          <span class="dot" :style="{ background: c }"></span>{{ k }}
        </span>
      </div>
    </div>
  </div>
</template>
