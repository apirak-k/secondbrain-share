import { expect, test } from 'claude-code/testing'
import { explain } from './model-router'
import { DEFAULT_TIERS, route } from './policy'

const card = { id: '1', at: 1, agentType: 'general-purpose', task: 'Count files', prompt: 'Count files', phase: 'done', ran: 'claude-haiku-5-5', would: 'claude-sonnet-5-6', outcome: 'moved', tier: 'fast', confidence: 0.97, saved: 0.26, why: '97% sure Haiku fits.', judge: 'long answer', risky: 0.1, effort: 'high → low' }

for (const surface of ['desktop', 'terminal'] as const) {
  test(`a row says what changed and what it saved, even in a narrow pane (${surface})`, async ($, on) => {
    let opened: string[] = []
    on('state.get', async ($, e, next) => {
      const held = ({ cards: { shape: 'cards-1', value: [card] }, open: { shape: 'open-1', value: opened } } as Record<string, unknown>)[(e as { key: string }).key]
      return held ? ({ value: { value: held, version: 1 } } as never) : next(e)
    })
    for (const ids of [[], ['1']]) {
      opened = ids
      const isOpen = ids.length > 0
      for (const bodyColumns of [16, 60]) {
        const ui = await $.ui.mount({ plugin: 'model-router', surface, component: 'Pane', requestId: 'model-router', props: { title: 'Models', isFocused: false, bodyColumns, placement: 'dock', scroll: { offset: 0, bodyRows: 20 }, view: {} } as never })
        expect(await ui.find({ text: /Sonnet → Haiku/ }), 'the change').toBeDefined()
        expect((await ui.find({ key: 'card-1' }))?.text, 'the saving').toBe(`saved $0.26 ${isOpen ? '▾' : '▸'}`)
        expect(Boolean(await ui.find({ text: /97% sure Haiku fits/ })), 'the reason, once opened').toBe(isOpen)
        expect(Boolean(await ui.find({ text: /^Effort high → low$/ })), 'the effort, once opened').toBe(isOpen)
        expect(await ui.find({ text: /general-purpose|long answer|Risk/ }), 'nothing else').toBeUndefined()
        for (const b of await ui.findAll({ type: 'Box' })) if (typeof b.props.width === 'number') expect(b.props.width, 'fits').toBeLessThanOrEqual(bodyColumns)
        await ui.unmount()
      }
    }
  })
}

test('the reason is one short sentence', () => {
  const policy = { tiers: { fast: 'haiku', balanced: 'sonnet', deep: 'opus' } } as never
  const pick = (confidence: number | null, risky = 0) => ({ tier: 'fast', confidence, risky }) as never
  expect(explain(pick(0.97), 'claude-opus-5-6', 'haiku', policy).why).toBe('97% sure Haiku fits.')
  expect(explain(pick(0.45), 'claude-opus-5-6', null, policy).why).toBe('Kept Opus: only 45% sure Haiku fits.')
  expect(explain(pick(null), 'claude-opus-5-6', null, policy).why).toBe('Kept Opus: not sure Haiku fits.')
  expect(explain(pick(0.9, 0.9), 'claude-opus-5-6', null, policy).why).toBe('Risky task, already on Opus.')
  expect(explain(null, 'claude-opus-5-6', null, policy).why).toBe('Kept Opus: the check gave no answer.')
})

test('the tiers name a family, never a version that goes out of date', () => {
  for (const name of Object.values(DEFAULT_TIERS)) expect(name).not.toMatch(/\d/)
  const policy = { tiers: DEFAULT_TIERS, minUpgradeConfidence: 0.3, minDowngradeConfidence: 0.6 }
  const pick = (tier: string, confidence: number) => ({ tier, confidence, risky: 0, effort: null, effortConfidence: null }) as never
  expect(route(pick('balanced', 0.9), { model: 'claude-opus-5-6[1m]' }, policy).model, 'down').toBe('sonnet')
  expect(route(pick('deep', 0.9), { model: 'claude-haiku-5-5' }, policy).model, 'up').toBe('opus')
  expect(route(pick('deep', 0.9), { model: 'claude-opus-5-6[1m]' }, policy).model, 'already there').toBe(null)
})
