<script setup lang="ts">
import {
  ArrowDownRight, ArrowRight, CalendarDays, ChevronDown, ChevronRight, CircleAlert,
  Filter, Globe, Info, Layers3, MapPin, MapPinned, Route, TriangleAlert, X,
} from '@lucide/vue'
import { computed, defineAsyncComponent, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import type { AtlasResult, Filters, Locale, Overlap } from './domain'
import {
  dateSpan, defaultFilters, districts, fetchAtlas, filterParams, initialView, kinds,
  localeTag, scheduleTime, validateWindow,
} from './domain'
import { messages } from './i18n'

const AtlasMap = defineAsyncComponent(() => import('./AtlasMap.vue'))
const initial = initialView(new URL(window.location.href))
const locale = ref<Locale>(initial.locale)
const text = computed(() => messages[locale.value])
const filters = reactive<Filters>({ ...initial.filters })
const selectedId = ref(initial.selectedId)
const data = ref<AtlasResult | null>(null)
const loading = ref(false)
const failed = ref(false)
const validation = ref<ReturnType<typeof validateWindow>>(null)
const workList = ref<HTMLElement | null>(null)
let activeRequest: AbortController | undefined
let appliedFilters = { ...initial.filters }

const works = computed(() => data.value?.works.features ?? [])
const overlaps = computed(() => data.value?.overlaps ?? [])
const selected = computed(() => works.value.find((work) => work.id === selectedId.value))
const selectedOverlaps = computed(() => overlaps.value.filter((pair) =>
  pair.first_id === selectedId.value || pair.second_id === selectedId.value,
))
const closureCount = computed(() => works.value.filter((work) => work.properties.kind === 'closure').length)
const hasOverlap = computed(() => new Set(overlaps.value.flatMap((pair) => [pair.first_id, pair.second_id])))
const formatDistance = (meters: number) => new Intl.NumberFormat(localeTag(locale.value), {
  style: 'unit', unit: 'meter', unitDisplay: 'short', maximumFractionDigits: 1,
}).format(meters)

function writeUrl() {
  const url = new URL(window.location.href)
  url.search = filterParams(appliedFilters).toString()
  if (locale.value === 'tr') url.searchParams.set('lang', 'tr')
  if (selectedId.value) url.searchParams.set('work', selectedId.value)
  window.history.replaceState(null, '', url)
}

function setLanguage(language: Locale) {
  locale.value = language
  writeUrl()
}

async function loadWorks(next: Filters) {
  validation.value = validateWindow(next)
  if (validation.value) return

  activeRequest?.abort()
  const request = new AbortController()
  activeRequest = request
  loading.value = true
  failed.value = false
  appliedFilters = { ...next }

  try {
    const result = await fetchAtlas(next, request.signal)
    if (request.signal.aborted) return
    data.value = result
    if (!result.works.features.some((work) => work.id === selectedId.value)) selectedId.value = ''
  } catch {
    if (request.signal.aborted) return
    data.value = null
    failed.value = true
  } finally {
    if (!request.signal.aborted) {
      loading.value = false
      writeUrl()
    }
  }
}

function reset() {
  Object.assign(filters, defaultFilters)
  selectedId.value = ''
  void loadWorks({ ...filters })
}

async function selectWork(id: string) {
  selectedId.value = id
  writeUrl()
  await nextTick()
  const heading = workList.value?.querySelector<HTMLHeadingElement>('#detail-title')
  heading?.focus({ preventScroll: true })
  heading?.scrollIntoView({ block: 'nearest' })
}

async function closeDetails() {
  const previous = selectedId.value
  selectedId.value = ''
  writeUrl()
  await nextTick()
  const control = Array.from(workList.value?.querySelectorAll<HTMLButtonElement>('button[data-work]') ?? [])
    .find((button) => button.dataset.work === previous)
  control?.focus()
}

function relatedWork(pair: Overlap) {
  const id = pair.first_id === selectedId.value ? pair.second_id : pair.first_id
  return works.value.find((work) => work.id === id)
}

watch(locale, (language) => {
  document.documentElement.lang = language
  document.title = language === 'en' ? 'Street Works Atlas' : 'Yol Çalışmaları Atlası'
}, { immediate: true })
onMounted(() => void loadWorks({ ...filters }))
onBeforeUnmount(() => activeRequest?.abort())
</script>

<template>
  <a class="skip-link" href="#work-inventory">{{ text.skip }}</a>
  <header class="topbar">
    <div class="shell topbar-content">
      <a class="brand" :href="locale === 'tr' ? '/?lang=tr' : '/'">
        <img src="/mark.svg" alt="" width="40" height="40" />
        <span>Street Works <strong>Atlas</strong></span>
      </a>
      <div class="topbar-actions">
        <span class="header-location"><MapPin :size="16" aria-hidden="true" />{{ text.location }}</span>
        <div class="language-switch" role="group" aria-label="Language / Dil">
          <Globe :size="16" aria-hidden="true" />
          <button type="button" lang="en" aria-label="English" :aria-pressed="locale === 'en'" @click="setLanguage('en')">EN</button>
          <button type="button" lang="tr" aria-label="Türkçe" :aria-pressed="locale === 'tr'" @click="setLanguage('tr')">TR</button>
        </div>
      </div>
    </div>
  </header>

  <main class="shell">
    <section class="overview" aria-labelledby="page-title">
      <div class="overview-copy">
        <h1 id="page-title">{{ text.heading }}</h1>
        <p>{{ text.intro }}</p>
      </div>
      <dl class="summary" aria-live="polite">
        <div><dt>{{ text.allResults }}</dt><dd>{{ data ? works.length : '–' }}</dd></div>
        <div><dt>{{ text.closures }}</dt><dd class="closure-value">{{ data ? closureCount : '–' }}</dd></div>
        <div><dt>{{ text.overlaps }}</dt><dd class="overlap-value">{{ data ? overlaps.length : '–' }}</dd></div>
      </dl>
    </section>

    <form class="filter-bar" novalidate @submit.prevent="loadWorks({ ...filters })">
      <label><span>{{ text.start }}</span><input v-model="filters.start" type="date" required :aria-invalid="!!validation" :aria-describedby="validation ? 'filter-error' : undefined" /></label>
      <label><span>{{ text.end }}</span><input v-model="filters.end" type="date" required :aria-invalid="!!validation" :aria-describedby="validation ? 'filter-error' : undefined" /></label>
      <label><span>{{ text.district }}</span><div class="select-wrap">
        <select v-model="filters.district"><option value="">{{ text.allDistricts }}</option>
          <option v-for="district in districts" :key="district" :value="district">{{ text.districts[district] }}</option>
        </select><ChevronDown :size="16" aria-hidden="true" />
      </div></label>
      <label><span>{{ text.kind }}</span><div class="select-wrap">
        <select v-model="filters.kind"><option value="">{{ text.allKinds }}</option>
          <option v-for="kind in kinds" :key="kind" :value="kind">{{ text.kinds[kind] }}</option>
        </select><ChevronDown :size="16" aria-hidden="true" />
      </div></label>
      <button class="primary-button" type="submit" :disabled="loading"><Filter :size="16" aria-hidden="true" />{{ text.apply }}</button>
      <button class="reset-button" type="button" @click="reset">{{ text.reset }}</button>
      <p v-if="validation" id="filter-error" class="field-error" role="alert"><CircleAlert :size="16" />{{ text[validation] }}</p>
    </form>

    <aside class="demo-note" aria-label="Demo data / Örnek veriler">
      <Info :size="17" aria-hidden="true" />
      <p><strong>{{ text.demo }}</strong> <span>{{ text.demoNotice }}</span></p>
    </aside>

    <div class="workspace">
      <section class="panel map-panel" aria-labelledby="map-title">
        <div class="panel-header">
          <div class="panel-title"><MapPinned :size="21" aria-hidden="true" /><h2 id="map-title">{{ text.map }}</h2></div>
          <span class="map-hint">{{ text.mapHint }}</span>
        </div>
        <AtlasMap :works="works" :selected="selectedId" :text="text" @select="selectWork" />
        <div class="map-legend">
          <div class="legend-items">
            <span v-for="kind in kinds" :key="kind"><i class="legend-line" :data-kind="kind"></i>{{ text.kinds[kind] }}</span>
          </div>
          <span class="timezone"><CalendarDays :size="15" aria-hidden="true" />{{ text.timezone }}</span>
        </div>
      </section>

      <section id="work-inventory" ref="workList" class="panel inventory" aria-labelledby="inventory-title" tabindex="-1">
        <div class="panel-header">
          <div class="panel-title"><Layers3 :size="20" aria-hidden="true" /><h2 id="inventory-title">{{ text.list }}</h2></div>
          <span v-if="data" class="count"><span class="sr-only">{{ text.allResults }}</span>{{ works.length }}</span>
        </div>

        <div class="inventory-content" :aria-busy="loading">
          <p v-if="loading" class="empty-state" role="status">{{ text.loading }}</p>
          <div v-else-if="failed" class="empty-state" role="alert">
            <CircleAlert :size="24" aria-hidden="true" /> <strong>{{ text.loadError }}</strong>
            <button type="button" class="text-button" @click="loadWorks(appliedFilters)">{{ text.retry }} <ArrowRight :size="15" /></button>
          </div>
          <div v-else-if="data && !works.length" class="empty-state" role="status">
            <Route :size="25" aria-hidden="true" /> <strong>{{ text.empty }}</strong><span>{{ text.emptyHint }}</span>
          </div>

          <ul v-else class="works">
            <li v-for="work in works" :key="work.id" :data-selected="selectedId === work.id">
              <button
                class="work-button"
                type="button"
                :data-work="work.id"
                :aria-expanded="selectedId === work.id"
                :aria-controls="selectedId === work.id ? 'work-details' : undefined"
                @click="selectedId === work.id ? closeDetails() : selectWork(work.id)"
              >
                <span class="work-icon" :data-kind="work.properties.kind"><Route :size="19" aria-hidden="true" /></span>
                <span class="work-copy">
                  <strong>{{ work.properties.title[locale] }}</strong>
                  <span>{{ text.districts[work.properties.district] }} · {{ work.properties.street }}</span>
                  <span class="work-meta">
                    <span class="badge" :data-kind="work.properties.kind">{{ text.kinds[work.properties.kind] }}</span>
                    <span class="work-dates">{{ dateSpan(work.properties.starts_at, work.properties.ends_at, locale) }}</span>
                  </span>
                </span>
                <span class="work-end">
                  <TriangleAlert v-if="hasOverlap.has(work.id)" class="overlap-icon" :size="16" aria-hidden="true" />
                  <span v-if="hasOverlap.has(work.id)" class="sr-only">{{ text.overlap }}</span>
                  <ChevronRight v-if="selectedId !== work.id" :size="17" aria-hidden="true" />
                  <ChevronDown v-else :size="17" aria-hidden="true" />
                </span>
              </button>

              <section v-if="selected && selectedId === work.id" id="work-details" class="work-details" aria-labelledby="detail-title">
                <div class="details-heading">
                  <h3 id="detail-title" tabindex="-1">{{ text.details }}</h3>
                  <button type="button" class="icon-button" :aria-label="text.close" @click="closeDetails"><X :size="17" /></button>
                </div>
                <p>{{ work.properties.notice[locale] }}</p>
                <dl class="schedule">
                  <dt>{{ text.window }}</dt>
                  <dd><time :datetime="work.properties.starts_at">{{ scheduleTime(work.properties.starts_at, locale) }}</time>
                    <span aria-hidden="true">–</span>
                    <time :datetime="work.properties.ends_at">{{ scheduleTime(work.properties.ends_at, locale) }}</time>
                  </dd>
                </dl>
                <div v-if="selectedOverlaps.length" class="overlaps">
                  <h4><TriangleAlert :size="15" aria-hidden="true" />{{ text.overlapsLabel }}</h4>
                  <ul>
                    <li v-for="pair in selectedOverlaps" :key="`${pair.first_id}-${pair.second_id}`">
                      <button class="related-button" type="button" @click="selectWork(relatedWork(pair)?.id ?? '')">
                        {{ relatedWork(pair)?.properties.title[locale] }}
                        <ArrowDownRight :size="15" aria-hidden="true" />
                      </button>
                      <p>
                        <time :datetime="pair.starts_at">{{ scheduleTime(pair.starts_at, locale) }}</time>
                        <span aria-hidden="true"> – </span>
                        <time :datetime="pair.ends_at">{{ scheduleTime(pair.ends_at, locale) }}</time>
                        <span> · {{ text.distance }} {{ formatDistance(pair.distance_meters) }}</span>
                      </p>
                    </li>
                  </ul>
                </div>
                <p v-else class="no-overlap">{{ text.noOverlap }}</p>
              </section>
            </li>
          </ul>
        </div>
      </section>
    </div>

  </main>

  <footer class="shell page-footer">
    <details><summary>{{ text.method }}</summary><p>{{ text.explain }}</p></details>
    <a href="/docs">{{ text.api }} <ArrowDownRight :size="14" aria-hidden="true" /></a>
  </footer>
</template>
