import { expect, mock, test } from 'claude-code/testing'

const props = { title: 'Mods', isFocused: false, bodyColumns: 60, placement: 'dock', scroll: { offset: 0, bodyRows: 40 }, view: {} } as never

for (const surface of ['desktop', 'terminal'] as const) {
  test(`switches a mod off, and Show opens a side pane (${surface})`, { timeoutMs: 20000 }, async ($, on) => {
    const files: Record<string, string> = {}
    const opened: string[] = []
    const find = (end: string) => Object.keys(files).find(k => k.endsWith(end))

    on('session.start', async ($, e) => ({ cwd: e.cwd }) as never)
    on('session.id', async () => ({ value: 'sid-123' }) as never)
    on('command.register', async () => ({ value: undefined }) as never)
    const clock = mock.clock(on, { now: new Date(2026, 9, 15, 21, 0).getTime() })
    on('ui.open', async ($, e) => {
      opened.push((e as { id: string }).id)
      return { value: { isPlaced: true } } as never
    })
    on('process.run', async () => ({ value: { exitCode: 0, stdout: '', stderr: '' } }) as never)
    on('fs.exists', async ($, e) => ({ value: (e as { path: string }).path in files }) as never)
    on('fs.read', async ($, e) => {
      const path = (e as { path: string }).path
      if (!(path in files)) throw new Error(`ENOENT ${path}`)
      return { value: files[path] } as never
    })
    on('fs.write', async ($, e) => {
      const { path, text } = e as { path: string; text: string }
      files[path] = text
      return { value: undefined } as never
    })
    on('fs.list', async () => ({ value: [] }) as never)
    mock.env(on, {})

    await $.session.start({ source: 'startup', cwd: '/Users/test/vault', surface, isInteractive: true } as never)
    await $.command.run({ command: 'mods', args: '' } as never)
    await clock.settle()
    expect(opened, '/mods opens the pane').toContain('mods')

    const v = await $.ui.mount({ plugin: 'mods', surface, component: 'Pane', requestId: 'mods', props })
    expect(await v.find({ text: 'Model Router' }), 'first row').toBeDefined()
    expect(await v.find({ text: 'Chat Inventory' }), 'last row').toBeDefined()
    expect(await v.find({ text: /Hidden: still on, the pane just stays closed\./ }), 'footer').toBeDefined()
    expect(await v.find({ text: /\/model-router/ }), 'slash command beside the name').toBeDefined()

    // Model Router: On to Off writes the whole file with its key set to false.
    await v.press({ key: 'toggle-model-router' })
    const sw = find('/.claude/mods/switches.json') ?? ''
    expect(sw, 'switches.json written under the home folder').not.toBe('')
    expect(JSON.parse(files[sw] ?? '{}'), 'model-router off').toEqual({ 'model-router': false })
    expect(await v.find({ text: 'Model Router is off in every chat.' }), 'note after the press').toBeDefined()

    // Chat Inventory: Hide, then Show, which clears the flag and leaves the empty request file for this chat.
    await v.press({ key: 'show-chat-inventory' })
    expect(JSON.parse(files[sw] ?? '{}'), 'desk hidden').toEqual({ 'model-router': false, 'chat-inventory:hidden': true })
    expect(find('/.claude/mods/.open-chat-inventory-sid-123'), 'no request on Hide').toBeUndefined()
    await v.press({ key: 'show-chat-inventory' })
    expect(JSON.parse(files[sw] ?? '{}'), 'desk shown').toEqual({ 'model-router': false })
    const ask = find('/.claude/mods/.open-chat-inventory-sid-123') ?? ''
    expect(ask, 'request file has the session id').not.toBe('')
    expect(files[ask], 'request file is empty').toBe('')

    // Off: Shown/Hidden cannot be pressed for that mod, and On brings the key back out.
    await v.press({ key: 'toggle-chat-inventory' })
    expect(await v.find({ key: 'show-chat-inventory' }), 'no Shown/Hidden button while off').toBeUndefined()
    expect(await v.find({ key: 'show-model-router' }), 'nor for Model Router, which is off').toBeUndefined()
    expect(JSON.parse(files[sw] ?? '{}'), 'both off').toEqual({ 'model-router': false, 'chat-inventory': false })
    await v.press({ key: 'toggle-model-router' })
    expect(JSON.parse(files[sw] ?? '{}'), 'model-router back on: key removed').toEqual({ 'chat-inventory': false })
  })
}

for (const surface of ['desktop', 'terminal'] as const) {
  test(`Shown/Hidden on Model Router flips its hidden key (${surface})`, { timeoutMs: 20000 }, async ($, on) => {
    const files: Record<string, string> = {}
    const find = (end: string) => Object.keys(files).find(k => k.endsWith(end))
    on('session.start', async ($, e) => ({ cwd: e.cwd }) as never)
    on('session.id', async () => ({ value: 'sid-123' }) as never)
    on('command.register', async () => ({ value: undefined }) as never)
    mock.clock(on, { now: new Date(2026, 9, 15, 21, 0).getTime() })
    on('process.run', async () => ({ value: { exitCode: 0, stdout: '', stderr: '' } }) as never)
    on('fs.exists', async ($, e) => ({ value: (e as { path: string }).path in files }) as never)
    on('fs.read', async ($, e) => {
      const path = (e as { path: string }).path
      if (!(path in files)) throw new Error(`ENOENT ${path}`)
      return { value: files[path] } as never
    })
    on('fs.write', async ($, e) => {
      const { path, text } = e as { path: string; text: string }
      files[path] = text
      return { value: undefined } as never
    })
    on('fs.list', async () => ({ value: [] }) as never)
    mock.env(on, {})

    await $.session.start({ source: 'startup', cwd: '/Users/test/vault', surface, isInteractive: true } as never)
    const v = await $.ui.mount({ plugin: 'mods', surface, component: 'Pane', requestId: 'mods', props })
    await v.press({ key: 'show-model-router' })
    const sw = find('/.claude/mods/switches.json') ?? ''
    expect(JSON.parse(files[sw] ?? '{}'), 'hidden key set').toEqual({ 'model-router:hidden': true })
    expect(await v.find({ text: 'Model Router is hidden in every chat.' }), 'note says hidden').toBeDefined()
    expect(await v.find({ text: 'Hidden' }), 'the row reads Hidden').toBeDefined()
    expect(find('/.claude/mods/.open-model-router-sid-123'), 'no request on Hide').toBeUndefined()

    await v.press({ key: 'show-model-router' })
    expect(JSON.parse(files[sw] ?? '{}'), 'hidden key removed').toEqual({})
    expect(await v.find({ text: 'Model Router is shown in every chat.' }), 'note says shown').toBeDefined()
  })
}

for (const surface of ['desktop', 'terminal'] as const) {
  test(`Open on a pane mod writes the open request only while it is On and Shown (${surface})`, { timeoutMs: 20000 }, async ($, on) => {
    const files: Record<string, string> = {}
    const find = (end: string) => Object.keys(files).find(k => k.endsWith(end))
    on('session.start', async ($, e) => ({ cwd: e.cwd }) as never)
    on('session.id', async () => ({ value: 'sid-123' }) as never)
    on('command.register', async () => ({ value: undefined }) as never)
    mock.clock(on, { now: new Date(2026, 9, 15, 21, 0).getTime() })
    on('process.run', async () => ({ value: { exitCode: 0, stdout: '', stderr: '' } }) as never)
    on('fs.exists', async ($, e) => ({ value: (e as { path: string }).path in files }) as never)
    on('fs.read', async ($, e) => {
      const path = (e as { path: string }).path
      if (!(path in files)) throw new Error(`ENOENT ${path}`)
      return { value: files[path] } as never
    })
    on('fs.write', async ($, e) => {
      const { path, text } = e as { path: string; text: string }
      files[path] = text
      return { value: undefined } as never
    })
    on('fs.list', async () => ({ value: [] }) as never)
    mock.env(on, {})

    await $.session.start({ source: 'startup', cwd: '/Users/test/vault', surface, isInteractive: true } as never)
    const v = await $.ui.mount({ plugin: 'mods', surface, component: 'Pane', requestId: 'mods', props })
    for (const name of ['chat-inventory', 'efficient-browser-use', 'model-router']) {
      expect(await v.find({ key: `open-${name}` }), `Open on ${name}`).toBeDefined()
    }

    await v.press({ key: 'open-chat-inventory' })
    const ask = find('/.claude/mods/.open-chat-inventory-sid-123') ?? ''
    expect(ask, 'open request written').not.toBe('')
    expect(files[ask], 'request file is empty').toBe('')
    expect(await v.find({ text: 'Chat Inventory opens in this chat within 3 seconds.' }), 'note').toBeDefined()

    // Hidden: Open cannot be pressed.
    await v.press({ key: 'show-chat-inventory' })
    expect(await v.find({ key: 'open-chat-inventory' }), 'no Open while hidden').toBeUndefined()
    await v.press({ key: 'show-chat-inventory' })
    expect(await v.find({ key: 'open-chat-inventory' }), 'Open again on an On and Shown mod').toBeDefined()
    // Off: Open cannot be pressed.
    await v.press({ key: 'toggle-chat-inventory' })
    expect(await v.find({ key: 'open-chat-inventory' }), 'no Open while off').toBeUndefined()
  })
}

// A fake machine: the files sit under any home folder, matched by the end of the path.
const disk: Record<string, string> = {
  '/.claude/mods/zeta-notes/.claude-plugin/plugin.json': JSON.stringify({ name: 'zeta-notes', description: 'Keeps short notes beside the chat' }),
  '/.claude/mods/zeta-notes/hooks/hooks.json': JSON.stringify({ modules: ['./register.tsx'] }),
  '/.claude/mods/zeta-notes/hooks/register.tsx': "const f = 'switches.json'\nawait $.command.register({ name: 'zeta', description: 'x' })",
  '/.claude/mods/plain-tool/.claude-plugin/plugin.json': JSON.stringify({ name: 'plain-tool', description: 'Does one plain thing' }),
  '/.claude/mods/plain-tool/hooks/hooks.json': JSON.stringify({ modules: ['./register.ts'] }),
  '/.claude/mods/plain-tool/hooks/register.ts': "await $.command.register({ name: 'plain' })",
  '/.claude/mods/not-a-mod/.claude-plugin/plugin.json': JSON.stringify({ name: 'not-a-mod' }),
  '/.claude/mods/not-a-mod/hooks/hooks.json': JSON.stringify({ hooks: {} }),
  '/.claude/mods/mods/.claude-plugin/plugin.json': JSON.stringify({ name: 'mods' }),
  '/.claude/mods/mods/hooks/hooks.json': JSON.stringify({ modules: ['./register.tsx'] }),
  '/.claude/mods/chat-inventory/.claude-plugin/plugin.json': JSON.stringify({ name: 'chat-inventory', description: 'long text' }),
  '/.claude/mods/chat-inventory/hooks/hooks.json': JSON.stringify({ modules: ['./register.tsx'] }),
  '/.claude/mods/chat-inventory/hooks/register.tsx': "readSwitch('switches.json')",
  '/opt/extra/alpha-env/.claude-plugin/plugin.json': JSON.stringify({ name: 'alpha-env', description: 'Found through the env list' }),
  '/opt/extra/alpha-env/hooks/hooks.json': JSON.stringify({ modules: ['./register.tsx'] }),
  '/opt/extra/alpha-env/hooks/register.tsx': "'switches.json'",
  '/.claude/plugins/cache/anthropic/skins/0.1.0/.claude-plugin/plugin.json': JSON.stringify({ name: 'skins', description: 'A very long text from its author' }),
  '/.claude/plugins/cache/anthropic/skins/0.1.0/hooks/hooks.json': JSON.stringify({ modules: ['./register.tsx'] }),
  '/.claude/plugins/cache/anthropic/skins/0.1.0/hooks/register.tsx': "await $.command.register({ name: 'skin' })",
  '/.claude/dev-mods/sid-123/brand-new/.claude-plugin/plugin.json': JSON.stringify({ name: 'brand-new', description: 'Made in this chat' }),
  '/.claude/dev-mods/sid-123/brand-new/hooks/hooks.json': JSON.stringify({ modules: ['./register.tsx'] }),
  '/.claude/dev-mods/sid-123/brand-new/hooks/register.tsx': "'switches.json'",
}
const dirs: Record<string, string[]> = {
  '/.claude/mods': ['zeta-notes', 'plain-tool', 'not-a-mod', 'mods', 'chat-inventory'],
  '/.claude/dev-mods/sid-123': ['brand-new'],
  '/.claude/plugins/cache': ['anthropic'],
  '/.claude/plugins/cache/anthropic': ['skins'],
  '/.claude/plugins/cache/anthropic/skins': ['0.1.0'],
}
const onDisk = (path: string) => Object.keys(disk).find(k => path.endsWith(k))

for (const surface of ['desktop', 'terminal'] as const) {
  test(`finds new mods by itself, and a mod without the switch gets a note (${surface})`, { timeoutMs: 20000 }, async ($, on) => {
    const files: Record<string, string> = {}
    on('session.start', async ($, e) => ({ cwd: e.cwd }) as never)
    on('session.id', async () => ({ value: 'sid-123' }) as never)
    on('command.register', async () => ({ value: undefined }) as never)
    mock.clock(on, { now: new Date(2026, 9, 16, 9, 0).getTime() })
    on('ui.open', async () => ({ value: { isPlaced: true } }) as never)
    on('process.run', async () => ({ value: { exitCode: 0, stdout: '', stderr: '' } }) as never)
    on('fs.exists', async ($, e) => {
      const path = (e as { path: string }).path
      return { value: path in files || onDisk(path) !== undefined } as never
    })
    on('fs.read', async ($, e) => {
      const path = (e as { path: string }).path
      if (path in files) return { value: files[path] } as never
      const k = onDisk(path)
      if (k === undefined) throw new Error(`ENOENT ${path}`)
      return { value: disk[k] } as never
    })
    on('fs.write', async ($, e) => {
      const { path, text } = e as { path: string; text: string }
      files[path] = text
      return { value: undefined } as never
    })
    on('fs.list', async ($, e) => {
      const path = ((e as { path?: string }).path ?? '').replace(/\/+$/, '')
      const dir = Object.keys(dirs).find(k => path.endsWith(k))
      if (dir) return { value: (dirs[dir] ?? []).map(name => ({ name, kind: 'dir', size: 0, mtimeMs: 0, isLink: false })) } as never
      const names = [...new Set(Object.keys(disk).filter(k => path.endsWith(k.slice(0, k.lastIndexOf('/')))).map(k => k.slice(k.lastIndexOf('/') + 1)))]
      if (!names.length) throw new Error(`ENOENT ${path}`)
      return { value: names.map(name => ({ name, kind: 'file', size: 10, mtimeMs: 0, isLink: false })) } as never
    })
    mock.env(on, { CLAUDE_CODE_PLUGIN_DIRS: '~/.claude/mods/context-meter:/opt/extra/alpha-env/' })

    await $.session.start({ source: 'startup', cwd: '/Users/test/vault', surface, isInteractive: true } as never)
    await $.command.run({ command: 'mods', args: '' } as never)
    const v = await $.ui.mount({ plugin: 'mods', surface, component: 'Pane', requestId: 'mods', props })

    // New mods appear, named from plugin.json, with the description and the slash command.
    expect(await v.find({ text: 'Zeta Notes' }), 'new mod in ~/.claude/mods').toBeDefined()
    expect(await v.find({ text: 'Keeps short notes beside the chat' }), 'its description').toBeDefined()
    expect(await v.find({ text: /\/zeta/ }), 'its slash command').toBeDefined()
    expect(await v.find({ key: 'toggle-zeta-notes' }), 'it reads switches.json, so it has On/Off').toBeDefined()
    expect(await v.find({ text: 'Alpha Env' }), 'mod from CLAUDE_CODE_PLUGIN_DIRS').toBeDefined()
    expect(await v.find({ text: 'Skins' }), 'mod installed from a marketplace').toBeDefined()
    expect(await v.find({ text: 'Themes and tidy tool rows' }), 'with our short words').toBeDefined()
    expect(await v.find({ text: 'Brand New' }), "this chat's own new mod").toBeDefined()
    expect(await v.find({ text: 'This chat only' }), 'labelled This chat only').toBeDefined()

    // No switch in its source: listed under the Always on line, with no toggle.
    expect(await v.find({ text: 'Plain Tool' }), 'plain-tool is listed').toBeDefined()
    expect(await v.find({ key: 'toggle-plain-tool' }), 'no toggle for plain-tool').toBeUndefined()
    expect(await v.find({ text: 'Always on' }), 'the line above them').toBeDefined()

    // Not mods: a plain plugin, and the switchboard itself.
    expect(await v.find({ text: 'Not A Mod' }), 'no modules key, not a mod').toBeUndefined()
    expect(await v.find({ key: 'toggle-mods' }), 'the switchboard skips itself').toBeUndefined()

    // Known ones keep their rows, names and extras.
    expect(await v.find({ text: 'Chat Inventory' }), 'chat-inventory keeps its known name').toBeDefined()
    expect(await v.find({ text: 'long text' }), 'and its known description').toBeUndefined()
    expect(await v.find({ key: 'open-chat-inventory' }), 'and its Open button').toBeDefined()
    expect(await v.find({ key: 'show-model-router' }), 'Model Router keeps Shown/Hidden').toBeDefined()
    expect(await v.find({ key: 'show-zeta-notes' }), 'a new mod has no Shown/Hidden').toBeUndefined()

    // Order: the old table, then new ones A to Z, then this chat's own.
    const order = (await v.findAll({ type: 'Box' })).map(b => b.key ?? '').filter(k => k.startsWith('row-')).map(k => k.slice(4))
    expect(order.slice(0, 3), 'old table first').toEqual(['chat-inventory', 'efficient-browser-use', 'model-router'])
    expect(order.slice(3), 'then switchable ones, then the always-on ones').toEqual(['alpha-env', 'zeta-notes', 'brand-new', 'plain-tool', 'skins'])

    // A found mod switches like a known one.
    await v.press({ key: 'toggle-zeta-notes' })
    const sw = Object.keys(files).find(k => k.endsWith('/.claude/mods/switches.json')) ?? ''
    expect(JSON.parse(files[sw] ?? '{}'), 'zeta-notes off').toEqual({ 'zeta-notes': false })
    expect(await v.find({ text: 'Zeta Notes is off in every chat.' }), 'note').toBeDefined()
  })
}

// Windows with the config folder on another drive (Nigel's setup), and Linux with CLAUDE_CONFIG_DIR=~/cc.
const setups = [
  { name: 'Windows, config on D:', env: { OS: 'Windows_NT', USERPROFILE: 'C:\\Users\\nigel', CLAUDE_CONFIG_DIR: 'D:\\MyApps\\Claude_Config' }, uname: '', want: 'D:/MyApps/Claude_Config/mods/switches.json' },
  { name: 'Linux, config in ~/cc', env: { HOME: '/home/tom', CLAUDE_CONFIG_DIR: '~/cc' }, uname: 'Linux\n', want: '/home/tom/cc/mods/switches.json' },
] as const
for (const s of setups) {
  test(`switches save in CLAUDE_CONFIG_DIR (${s.name})`, { timeoutMs: 20000 }, async ($, on) => {
    const files: Record<string, string> = {}
    const ran: string[][] = []
    on('session.start', async ($, e) => ({ cwd: e.cwd }) as never)
    on('session.id', async () => ({ value: 'sid-9' }) as never)
    on('command.register', async () => ({ value: undefined }) as never)
    const clock = mock.clock(on, { now: new Date(2026, 10, 13, 12, 0).getTime() })
    on('ui.open', async () => ({ value: { isPlaced: true } }) as never)
    on('process.run', async ($, e) => {
      const argv = (e as { argv: string[] }).argv
      ran.push(argv)
      return { value: { exitCode: 0, stdout: argv[0] === 'uname' ? s.uname : '', stderr: '' } } as never
    })
    on('fs.exists', async ($, e) => ({ value: (e as { path: string }).path in files }) as never)
    on('fs.read', async ($, e) => {
      const path = (e as { path: string }).path
      if (!(path in files)) throw new Error(`ENOENT ${path}`)
      return { value: files[path] } as never
    })
    on('fs.write', async ($, e) => {
      const { path, text } = e as { path: string; text: string }
      files[path] = text
      return { value: undefined } as never
    })
    on('fs.list', async () => ({ value: [] }) as never)
    mock.env(on, { ...s.env })

    await $.session.start({ source: 'startup', cwd: '/work', surface: 'terminal', isInteractive: true } as never)
    await $.command.run({ command: 'mods', args: '' } as never)
    await clock.settle()
    const v = await $.ui.mount({ plugin: 'mods', surface: 'terminal', component: 'Pane', requestId: 'mods', props })
    await v.press({ key: 'toggle-model-router' })
    // The test host is a Mac, where a D:/ path is read against the plugin folder; on Windows it is the D: drive.
    const at = Object.keys(files).find(k => k === s.want || k.endsWith(`/${s.want}`)) ?? ''
    expect(JSON.parse(files[at] ?? '{}'), `switches.json at ${s.want}; written: ${Object.keys(files).join(', ')}`).toEqual({ 'model-router': false })
    expect(await v.find({ text: 'Model Router is off in every chat.' }), 'no error note').toBeDefined()
    if ('OS' in s.env) expect(ran.some(a => a[0] === 'mkdir'), 'no mkdir on Windows').toBe(false)
  })
}
