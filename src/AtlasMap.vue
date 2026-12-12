<script setup lang="ts">
import { Crosshair, Minus, Plus } from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as maplibregl from 'maplibre-gl'
import type { GeoJSONSource, Map as MapInstance, StyleSpecification } from 'maplibre-gl'
import type { FeatureCollection, LineString, Point } from 'geojson'
import type { WorkFeature } from './domain'
import { colors } from './domain'
import type { Messages } from './i18n'
import 'maplibre-gl/dist/maplibre-gl.css'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'

maplibregl.setWorkerUrl(workerUrl)

const props = defineProps<{ works: WorkFeature[]; selected: string; text: Messages }>()
const emit = defineEmits<{ select: [id: string] }>()
const target = ref<HTMLDivElement | null>(null)
const state = ref<'loading' | 'ready' | 'segments' | 'unavailable'>('loading')
const isInteractive = computed(() => state.value === 'ready' || state.value === 'segments')
const center: [number, number] = [28.982, 41.028]
const initialBounds: [[number, number], [number, number]] = [[28.960, 41.012], [29.006, 41.045]]
const fallbackStyle: StyleSpecification = {
  version: 8,
  sources: {},
  layers: [{ id: 'background', type: 'background', paint: { 'background-color': '#e6ebe5' } }],
}
const mapRequest = new AbortController()
let map: MapInstance | undefined
let resize: ResizeObserver | undefined
let usingBasemap = false
type MapProperties = { workId: string; kind: string }

function fitWorks(works = props.works, duration = 300) {
  if (!map) return
  const bounds = new maplibregl.LngLatBounds()
  for (const work of works) {
    for (const [longitude, latitude] of work.geometry.coordinates) {
      if (longitude !== undefined && latitude !== undefined) bounds.extend([longitude, latitude])
    }
  }
  const padding = Math.min(86, Math.round(map.getContainer().clientWidth * 0.16))
  const animate = !window.matchMedia('(prefers-reduced-motion: reduce)').matches
  map.fitBounds(bounds.isEmpty() ? initialBounds : bounds, { padding, maxZoom: 15.1, duration: animate ? duration : 0 })
}

function applySelection() {
  if (!map?.getLayer('selected-work')) return
  map.setFilter('selected-work', ['==', ['id'], props.selected])
  map.setPaintProperty('work-markers', 'circle-radius', [
    'case', ['==', ['id'], props.selected], 9, 6,
  ])
}

function updateSources() {
  const works = map?.getSource<GeoJSONSource>('works')
  const markers = map?.getSource<GeoJSONSource>('markers')
  if (!works || !markers) return
  const segments: FeatureCollection<LineString, MapProperties> = { type: 'FeatureCollection', features: [] }
  const points: FeatureCollection<Point, MapProperties> = { type: 'FeatureCollection', features: [] }
  for (const work of props.works) {
    const properties = { workId: work.id, kind: work.properties.kind }
    segments.features.push({ type: 'Feature', geometry: work.geometry, properties })
    const coordinates = work.geometry.coordinates
    const middle = coordinates[Math.floor((coordinates.length - 1) / 2)]
    const next = coordinates[Math.ceil((coordinates.length - 1) / 2)]
    if (!middle || !next) continue
    const [lon, lat] = middle
    const [nextLon, nextLat] = next
    if (lon === undefined || lat === undefined || nextLon === undefined || nextLat === undefined) continue
    points.features.push({
      type: 'Feature',
      geometry: { type: 'Point', coordinates: [(lon + nextLon) / 2, (lat + nextLat) / 2] },
      properties,
    })
  }
  works.setData(segments)
  markers.setData(points)
  applySelection()
}

function addLayers() {
  if (!map) return
  const empty: FeatureCollection = { type: 'FeatureCollection', features: [] }
  map.addSource('works', { type: 'geojson', data: empty, promoteId: 'workId' })
  map.addSource('markers', { type: 'geojson', data: empty, promoteId: 'workId' })
  const workColor: maplibregl.ExpressionSpecification = [
    'match', ['get', 'kind'], 'closure', colors.closure, 'lane', colors.lane, colors.utility,
  ]
  map.addLayer({
    id: 'work-casing', type: 'line', source: 'works',
    layout: { 'line-cap': 'round', 'line-join': 'round' },
    paint: { 'line-color': '#fffefb', 'line-width': 10, 'line-opacity': 0.96 },
  })
  map.addLayer({
    id: 'selected-work', type: 'line', source: 'works',
    layout: { 'line-cap': 'round', 'line-join': 'round' },
    paint: { 'line-color': '#163c32', 'line-width': 16, 'line-opacity': 0.32 },
  })
  map.addLayer({
    id: 'work-segments', type: 'line', source: 'works',
    layout: { 'line-cap': 'round', 'line-join': 'round' },
    paint: { 'line-color': workColor, 'line-width': 5.5 },
  })
  map.addLayer({
    id: 'work-markers', type: 'circle', source: 'markers',
    paint: { 'circle-color': workColor, 'circle-stroke-color': '#fffefb', 'circle-stroke-width': 2.5 },
  })
  updateSources()
  fitWorks(undefined, 0)
  if (props.selected) focusSelection(0)
}

function focusSelection(duration = 350) {
  const item = props.works.find((work) => work.id === props.selected)
  if (item) fitWorks([item], duration)
}

function hitWork({ x, y }: maplibregl.Point) {
  if (!map?.getLayer('work-markers')) return undefined
  return map.queryRenderedFeatures([[x - 8, y - 8], [x + 8, y + 8]], {
    layers: ['work-markers', 'work-segments'],
  })[0]?.properties.workId
}

async function loadBasemap() {
  const timeout = window.setTimeout(() => mapRequest.abort(), 5000)
  try {
    const response = await fetch('https://tiles.openfreemap.org/styles/positron', { signal: mapRequest.signal })
    if (!response.ok) return fallbackStyle
    const style = await response.json() as StyleSpecification
    usingBasemap = true
    return style
  } catch {
    return fallbackStyle
  } finally {
    window.clearTimeout(timeout)
  }
}

onMounted(async () => {
  const node = target.value
  if (!node) return

  try {
    const style = await loadBasemap()
    if (!node.isConnected) return
    map = new maplibregl.Map({
      container: node, style, center, zoom: 12.8,
      minZoom: 10, maxZoom: 18, attributionControl: { compact: false },
      dragRotate: false, pitchWithRotate: false, scrollZoom: false,
      touchPitch: false, renderWorldCopies: false,
    })
    map.touchZoomRotate.disableRotation()
    map.getCanvas().setAttribute('aria-label', props.text.mapReady)
    map.on('style.load', () => {
      addLayers()
      state.value = usingBasemap ? 'ready' : 'segments'
    })
    map.on('error', () => {
      if (usingBasemap && map) {
        const hasSegments = !!map.getSource('works')
        if (hasSegments) state.value = 'segments'
        else map.setStyle(fallbackStyle, { diff: false })
        usingBasemap = false
      }
    })
    map.on('click', (event) => {
      const id: unknown = hitWork(event.point)
      if (typeof id === 'string') emit('select', id)
    })
    map.on('mousemove', (event) => {
      if (map) map.getCanvas().style.cursor = hitWork(event.point) ? 'pointer' : ''
    })
    resize = new ResizeObserver(() => map?.resize())
    resize.observe(node)
  } catch {
    state.value = 'unavailable'
  }
})

watch(() => props.works, () => {
  updateSources()
  if (props.selected) focusSelection(0)
  else fitWorks(undefined, 0)
})
watch(() => props.selected, (selected) => {
  applySelection()
  if (selected) focusSelection()
})
watch(() => props.text, () => map?.getCanvas().setAttribute('aria-label', props.text.mapReady))
onBeforeUnmount(() => {
  mapRequest.abort()
  resize?.disconnect()
  map?.remove()
})
</script>

<template>
  <div class="map-frame" :data-map-state="state">
    <div ref="target" class="map-canvas"></div>
    <div v-if="state === 'unavailable'" class="map-message" role="status">{{ text.mapUnavailable }}</div>
    <div v-if="state === 'segments'" class="tile-message" role="status">{{ text.basemapUnavailable }}</div>
    <div v-if="isInteractive" class="map-controls">
      <button type="button" :title="text.fit" :aria-label="text.fit" @click="fitWorks()"><Crosshair :size="19" /></button>
      <div class="zoom-group">
        <button type="button" :title="text.zoomIn" :aria-label="text.zoomIn" @click="map?.zoomIn()"><Plus :size="19" /></button>
        <button type="button" :title="text.zoomOut" :aria-label="text.zoomOut" @click="map?.zoomOut()"><Minus :size="19" /></button>
      </div>
    </div>
  </div>
</template>
