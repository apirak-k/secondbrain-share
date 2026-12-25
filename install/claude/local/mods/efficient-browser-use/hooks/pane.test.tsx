import { expect, test } from 'claude-code/testing'

const shot = { id: '1', at: 1, tool: 'mcp__Claude_Browser__computer', action: 'shrank', w: 1211, h: 908, nw: 606, nh: 454, before: 1466, after: 367 }
const values: Record<string, { shape: string; value: unknown }> = {
  shots: { shape: 'shots-1', value: [shot] },
  thumbs: { shape: 'thumbs-1', value: { '1': 'AAAA' } },
  totals: { shape: 'totals-1', value: { seen: 1, images: 1, before: 1466, after: 367, pasted: 2 } },
}

for (const surface of ['desktop', 'terminal'] as const) {
  test(`a row shows the small picture and the tokens saved, even in a narrow pane (${surface})`, async ($, on) => {
    on('state.get', async ($, e, next) => {
      const v = values[(e as { key: string }).key]
      return v ? ({ value: { value: v, version: 1 } } as never) : next(e)
    })
    for (const bodyColumns of [16, 30, 60]) {
      const ui = await $.ui.mount({ plugin: 'efficient-browser-use', surface, component: 'Pane', requestId: 'efficient-browser-use', props: { title: 'Pictures', isFocused: false, bodyColumns, placement: 'dock', scroll: { offset: 0, bodyRows: 20 }, view: {} } as never })
      expect(await ui.find({ text: /1 of 1 shrunk · 1\.1k tokens saved/ }), 'summary').toBeDefined()
      expect((await ui.find({ key: 'shot-1' }))?.text, 'the saving').toBe('-1.1k ▸')
      const svgs = surface === 'desktop' ? await ui.findAll({ type: 'Svg' as never }) : []
      expect(svgs.length, 'the small picture, where pictures draw').toBe(surface === 'desktop' ? 1 : 0)
      for (const b of await ui.findAll({ type: 'Box' })) if (typeof b.props.width === 'number') expect(b.props.width, 'fits').toBeLessThanOrEqual(bodyColumns)
      await ui.unmount()
    }
  })
}
