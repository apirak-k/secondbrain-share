// The "Subagent Model Selector" pane: one card per subagent the mod looked at. It shows the task,
// Haiku's tier and confidence, the model the subagent ran on, the one it would have run on, and
// the dollars saved once it ends. A card opens to Haiku's whole answer and the detail file.
import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'
import type { PickCard } from '../types'

type On = Parameters<Register>[0]

const NAME = 'model-router'
export const PANE = 'model-router'
// The name a person reads; the folder, switch key and /model-router keep the old name.
export const PANE_TITLE = 'Models'
const MAX_CARDS = 20

const ACCENT = '#d97757'
const GOOD = '#16a34a'
const BAD = '#dc2626'

export const cardsAtom = atom({ plugin: 'model-router', key: 'cards' } as const, [] as PickCard[], { shape: 'cards-1' })
export const openAtom = atom({ plugin: 'model-router', key: 'open' } as const, [] as string[], { shape: 'open-1' })
// How many judge calls run now: two subagents can start at once.
export const busyAtom = atom({ plugin: 'model-router', key: 'busy' } as const, 0)
export const offAtom = atom({ plugin: 'model-router', key: 'off' } as const, false)

// Module variables start over on a reload; the cards live in $.state.
let seq = 0
// The person closed the pane: the mod stops opening it until /model-router asks.
let closed = false
// switches.json says "model-router:hidden": the mod never opens the pane by itself.
let switchHidden = false

export function resetPane() {
  seq = 0
  closed = false
  switchHidden = false
}

export function setSwitchHidden(hidden: boolean) {
  switchHidden = hidden
}

/** asked: the person asked for the pane (a command, or Open in /mods). That always opens it. */
export async function openPane($: EngineInterface, asked = false) {
  if (asked) closed = false
  else if (closed || switchHidden) return
  try {
    await $.ui.open({ id: PANE, title: PANE_TITLE })
  } catch {
    // The pane is a nicety: the routing never waits on it.
  }
}

export async function closePane($: EngineInterface) {
  try {
    await $.ui.close({ id: PANE })
  } catch {
    // Not open.
  }
}

export async function addCard($: EngineInterface, card: Omit<PickCard, 'id' | 'at'>): Promise<string> {
  const at = await $.clock.now()
  const list = (await read($, cardsAtom)) ?? []
  seq = Math.max(seq, ...list.map(c => Number(c.id) || 0)) + 1
  const id = String(seq)
  await update($, cardsAtom, l => [{ ...card, id, at }, ...(l ?? [])].slice(0, MAX_CARDS))
  return id
}

/** true when a judge call starts, false when it ends. */
export async function setBusy($: EngineInterface, busy: boolean) {
  await update($, busyAtom, n => Math.max(0, (typeof n === 'number' ? n : 0) + (busy ? 1 : -1)))
}

export async function setOff($: EngineInterface, off: boolean) {
  await update($, offAtom, () => off)
}

export async function setCard($: EngineInterface, id: string, change: Partial<PickCard>) {
  await update($, cardsAtom, l => (l ?? []).map(c => (c.id === id ? { ...c, ...change } : c)))
}

// ---------- words ----------

/** Haiku, Sonnet or Opus from a model id; anything else as it is. */
export function family(model: string | undefined): string {
  if (!model) return 'unknown'
  if (/haiku/i.test(model)) return 'Haiku'
  if (/sonnet/i.test(model)) return 'Sonnet'
  if (/opus/i.test(model)) return 'Opus'
  if (/fable/i.test(model)) return 'Fable'
  return model
}

const cut = (s: string, n: number) => (s.length > n ? `${s.slice(0, Math.max(0, n - 1))}…` : s)
const money = (v: number) => `$${Math.abs(v) < 0.01 ? Math.abs(v).toFixed(4) : Math.abs(v).toFixed(2)}`

// ---------- hooks ----------

function noop() {}

export function registerPane(on: On) {
  on('ui.close', async ($, e, next) => {
    if (e.id === PANE && e.origin.kind === 'person') closed = true
    return next(e)
  }).catch(($, e, next) => next(e))

  on('ui.press', { plugin: NAME }, async ($, e, next) => {
    if (e.element.startsWith('card-')) {
      const id = e.element.slice('card-'.length)
      await update($, openAtom, l => ((l ?? []).includes(id) ? (l ?? []).filter(x => x !== id) : [...(l ?? []), id]))
      return { element: e.element }
    }
    return next(e)
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const els = $.ui.resolve(e)
    const { Box, Text, Button } = els
    if (await read($, offAtom)) return <Text dimColor>Turned off. Open /mods to turn it on.</Text>
    const width = Math.max(14, e.props.bodyColumns)
    const cards = (await read($, cardsAtom)) ?? []
    const open = (await read($, openAtom)) ?? []

    const saved = cards.filter(c => typeof c.saved === 'number').reduce((n, c) => n + (c.saved ?? 0), 0)
    const moved = cards.filter(c => c.outcome === 'moved' || c.outcome === 'forced').length

    const row = (c: PickCard) => {
      const isOpen = open.includes(c.id)
      const live = c.phase === 'judging' || c.phase === 'running'
      const mark = c.phase === 'failed' ? '✗' : c.phase === 'done' ? '✓' : '●'
      const markColor = c.phase === 'failed' ? BAD : live ? ACCENT : GOOD
      const end =
        c.phase === 'judging'
          ? 'judging'
          : c.phase === 'running'
            ? 'running'
            : c.phase === 'failed'
              ? 'did not start'
              : typeof c.saved === 'number'
                ? c.saved >= 0
                  ? `saved ${money(c.saved)}`
                  : `cost ${money(c.saved)} more`
                : 'done'
      const route = c.ran === undefined ? '' : c.ran === c.would ? family(c.ran) : `${family(c.would)} → ${family(c.ran)}`
      return (
        <Box key={`c-${c.id}`} flexDirection="column" width={width}>
          <Box flexDirection="row" flexWrap="wrap" columnGap={1} width={width}>
            <Text>
              <Text color={markColor}>{mark}</Text>
              {route ? ` ${route}` : ''}
            </Text>
            <Button key={`card-${c.id}`} plain dimColor onPress={noop}>
              {`${end} ${isOpen ? '▾' : '▸'}`}
            </Button>
          </Box>
          {isOpen ? (
            <Box key={`d-${c.id}`} flexDirection="column" width={width} paddingLeft={2}>
              <Text wrap="wrap">{cut(c.task || 'Subagent', 200)}</Text>
              {c.why ? <Text dimColor wrap="wrap">{c.why}</Text> : null}
              {c.effort ? <Text dimColor wrap="wrap">{`Effort ${c.effort}`}</Text> : null}
            </Box>
          ) : null}
        </Box>
      )
    }

    return (
      <Box flexDirection="column" width={width}>
        <Text dimColor wrap="wrap">
          {`${cards.length} subagent${cards.length === 1 ? '' : 's'} · ${moved} moved · ${saved < 0 ? 'extra cost' : 'saved'} ${money(saved)}`}
        </Text>
        <Box flexDirection="column" marginTop={1}>
          {cards.map(row)}
        </Box>
      </Box>
    )
  })
}
