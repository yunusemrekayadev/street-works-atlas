import type { Feature, FeatureCollection, LineString } from 'geojson'

export const districts = ['beyoglu', 'fatih', 'besiktas'] as const
export const kinds = ['closure', 'lane', 'utility'] as const

export type District = typeof districts[number]
export type Kind = typeof kinds[number]
export type Locale = 'en' | 'tr'
export type LocalizedText = Record<Locale, string>

export interface WorkProperties {
  title: LocalizedText
  street: string
  district: District
  kind: Kind
  notice: LocalizedText
  starts_at: string
  ends_at: string
}

export type WorkFeature = Feature<LineString, WorkProperties> & { id: string }

export interface WorkCollection extends FeatureCollection<LineString, WorkProperties> {
  features: WorkFeature[]
}

export interface Overlap {
  first_id: string
  second_id: string
  starts_at: string
  ends_at: string
  distance_meters: number
}

export interface AtlasResult {
  works: WorkCollection
  overlaps: Overlap[]
  distance_threshold_meters: number
}

export interface Filters {
  start: string
  end: string
  district: District | ''
  kind: Kind | ''
}

export const defaultFilters: Filters = {
  start: '2026-12-14',
  end: '2026-12-20',
  district: '',
  kind: '',
}

export const colors: Record<Kind, string> = {
  closure: '#b23e33',
  lane: '#925514',
  utility: '#0a776d',
}

export function initialView(url: URL): { filters: Filters; locale: Locale; selectedId: string } {
  const { searchParams } = url
  const district = districts.find((value) => value === searchParams.get('district')) ?? ''
  const kind = kinds.find((value) => value === searchParams.get('kind')) ?? ''
  const start = searchParams.get('start') ?? defaultFilters.start
  const end = searchParams.get('end') ?? defaultFilters.end
  const dates = validateWindow({ start, end }) ? defaultFilters : { start, end }
  const language = searchParams.get('lang')
  return {
    filters: { start: dates.start, end: dates.end, district, kind },
    locale: language === 'tr' ? 'tr' : 'en',
    selectedId: searchParams.get('work') ?? '',
  }
}

export function validateWindow(filters: Pick<Filters, 'start' | 'end'>) {
  const values = [filters.start, filters.end].map((date) => {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || date.startsWith('0000') || date === '9999-12-31') return NaN
    const timestamp = Date.parse(date)
    if (!Number.isFinite(timestamp) || new Date(timestamp).toISOString().slice(0, 10) !== date) return NaN
    return timestamp
  })
  const [start = NaN, end = NaN] = values
  if (!Number.isFinite(start) || !Number.isFinite(end) || start > end) return 'invalidDates'
  if ((end - start) / 86_400_000 >= 31) return 'longWindow'
  return null
}

export function filterParams(filters: Filters) {
  const params = new URLSearchParams({ start: filters.start, end: filters.end })
  if (filters.district) params.set('district', filters.district)
  if (filters.kind) params.set('kind', filters.kind)
  return params
}

export async function fetchAtlas(filters: Filters, signal: AbortSignal): Promise<AtlasResult> {
  const response = await fetch(`/api/atlas?${filterParams(filters)}`, { signal })
  if (!response.ok) throw new Error(`Atlas returned HTTP ${response.status}`)
  return response.json() as Promise<AtlasResult>
}

export const localeTag = (locale: Locale) => locale === 'tr' ? 'tr-TR' : 'en-GB'

export function dateSpan(start: string, end: string, locale: Locale) {
  const format = new Intl.DateTimeFormat(localeTag(locale), {
    day: 'numeric', month: 'short', timeZone: 'Europe/Istanbul',
  })
  return format.formatRange(new Date(start), new Date(end))
}

export function scheduleTime(date: string, locale: Locale) {
  return new Intl.DateTimeFormat(localeTag(locale), {
    day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit',
    hourCycle: 'h23', timeZone: 'Europe/Istanbul',
  }).format(new Date(date))
}
