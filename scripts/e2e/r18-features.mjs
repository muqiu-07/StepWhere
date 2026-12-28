import { execFileSync, spawn } from 'node:child_process'
import fs from 'node:fs'
import net from 'node:net'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..')
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

function freePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer()
    server.once('error', reject)
    server.listen(0, '127.0.0.1', () => {
      const port = server.address().port
      server.close(() => resolve(port))
    })
  })
}

async function waitForHttp(url, timeout = 20000) {
  const started = Date.now()
  while (Date.now() - started < timeout) {
    try {
      const response = await fetch(url)
      if (response.ok) return
    } catch {
      // Wait for local startup.
    }
    await sleep(120)
  }
  throw new Error(`等待服务超时：${url}`)
}

function findChrome() {
  const candidates = [
    process.env.CHROME_PATH,
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  ].filter(Boolean)
  const found = candidates.find((candidate) => fs.existsSync(candidate))
  if (!found) throw new Error('未找到 Chrome/Edge；可用 CHROME_PATH 指定')
  return found
}

if (typeof WebSocket !== 'function') {
  throw new Error('当前 Node 不支持 WebSocket；请使用 Node 22+')
}

const serverPort = await freePort()
const cdpPort = await freePort()
const temporaryRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'stepwhere-r18-e2e-'))
const profileDir = path.join(temporaryRoot, 'chrome-profile')
const downloadDir = path.join(temporaryRoot, 'downloads')
const databasePath = path.join(temporaryRoot, 'e2e.sqlite3')
fs.mkdirSync(profileDir, { recursive: true })
fs.mkdirSync(downloadDir, { recursive: true })

const python = process.env.STEPWHERE_PYTHON
  || (process.platform === 'win32'
    ? path.join(repoRoot, '.venv', 'Scripts', 'python.exe')
    : path.join(repoRoot, '.venv', 'bin', 'python'))

const environment = {
  ...process.env,
  STEPWHERE_DB_PATH: databasePath,
  STEPWHERE_MODEL_MODE: 'off',
  STEPWHERE_STATIC_DIR: path.join(repoRoot, 'app', 'dist'),
  STEPWHERE_PRACTICE_FILE: path.join(
    repoRoot,
    'app',
    'src',
    'fixtures',
    'practice-cases.json',
  ),
  STEPWHERE_RATE_LIMIT_PER_MIN: '0',
  STEPWHERE_DAILY_DIAGNOSE_LIMIT: '0',
}
delete environment.DEEPSEEK_API_KEY

const baseUrl = `http://127.0.0.1:${serverPort}`
async function api(method, route, body) {
  const response = await fetch(`${baseUrl}${route}`, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : {},
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!response.ok) {
    throw new Error(`${method} ${route} -> ${response.status}: ${await response.text()}`)
  }
  return response.json()
}

const server = spawn(
  python,
  [
    '-m',
    'uvicorn',
    'server.main:app',
    '--host',
    '127.0.0.1',
    '--port',
    String(serverPort),
    '--no-access-log',
  ],
  { cwd: repoRoot, env: environment, stdio: 'ignore' },
)

const chrome = spawn(
  findChrome(),
  [
    '--headless=new',
    '--disable-gpu',
    '--no-first-run',
    `--remote-debugging-port=${cdpPort}`,
    `--user-data-dir=${profileDir}`,
    'about:blank',
  ],
  { stdio: 'ignore' },
)

let websocket
try {
  await waitForHttp(`${baseUrl}/api/health`)
  await waitForHttp(`http://127.0.0.1:${cdpPort}/json/version`)

  const learnerId = 'anon_deadbeef01'
  const practiceFixture = JSON.parse(
    fs.readFileSync(
      path.join(repoRoot, 'app', 'src', 'fixtures', 'practice-cases.json'),
      'utf8',
    ),
  ).cases[0]
  const practiceAttempt = await api('POST', '/api/attempts', {
    case_id: practiceFixture.case_id,
    raw_input: practiceFixture.sample_input,
    learner_id: learnerId,
  })
  await api(
    'PUT',
    `/api/attempts/${practiceAttempt.attempt.attempt_id}/steps`,
    {
      steps: practiceAttempt.steps.map((step) => ({
        seq: step.seq,
        content: step.content,
      })),
    },
  )
  await api(
    'POST',
    `/api/attempts/${practiceAttempt.attempt.attempt_id}/diagnose`,
  )
  // Test-only setup so the candidate row has an existing assigned variant state.
  execFileSync(
    python,
    [
      '-c',
      "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute(\"UPDATE mistake_patterns SET variant_case_id='case_011', variant_status='assigned' WHERE learner_id=?\",(sys.argv[2],)); c.commit(); c.close()",
      databasePath,
      learnerId,
    ],
    { stdio: 'ignore' },
  )

  const case001 = JSON.parse(
    fs.readFileSync(
      path.join(repoRoot, 'eval', 'cases', '001-limit-01', 'case.json'),
      'utf8',
    ),
  )
  const retryAttempt = await api('POST', '/api/attempts', {
    case_id: 'case_001',
    raw_input: case001.student_raw_input,
    learner_id: 'anon_beefbeef01',
  })
  await api(
    'PUT',
    `/api/attempts/${retryAttempt.attempt.attempt_id}/steps`,
    {
      steps: retryAttempt.steps.map((step) => ({
        seq: step.seq,
        content: step.content,
      })),
    },
  )
  await api(
    'POST',
    `/api/attempts/${retryAttempt.attempt.attempt_id}/diagnose`,
  )

  const practiceState = {
    version: 1,
    activeCaseId: 'case_901',
    records: {
      case_901: {
        startedAt: '2026-12-27T08:50:00.000Z',
        elapsedMs: 37000,
        guessedK: 2,
        systemK: 2,
        guessOutcome: 'hit',
        retryResult: 'incorrect',
        selfAssessment: 'missed',
        completedAt: '2026-12-27T08:50:37.000Z',
      },
      case_902: {
        startedAt: '2026-12-27T08:51:00.000Z',
        elapsedMs: 12000,
        guessedK: 2,
        systemK: 2,
        guessOutcome: 'hit',
        retryResult: 'correct',
        selfAssessment: 'correct',
        completedAt: '2026-12-27T08:51:12.000Z',
      },
    },
  }

  const targets = await (
    await fetch(`http://127.0.0.1:${cdpPort}/json/list`)
  ).json()
  const target = targets.find((item) => item.type === 'page')
  websocket = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise((resolve, reject) => {
    websocket.onopen = resolve
    websocket.onerror = reject
  })

  let nextId = 1
  const pending = new Map()
  const consoleErrors = []
  websocket.onmessage = (event) => {
    const message = JSON.parse(event.data)
    if (message.id) {
      const waiter = pending.get(message.id)
      if (waiter) {
        pending.delete(message.id)
        if (message.error) waiter.reject(new Error(message.error.message))
        else waiter.resolve(message.result)
      }
      return
    }
    if (
      message.method === 'Runtime.consoleAPICalled' &&
      message.params.type === 'error'
    ) {
      consoleErrors.push(
        message.params.args
          .map((argument) => argument.value ?? argument.description ?? '')
          .join(' '),
      )
    }
  }
  const send = (method, params = {}) =>
    new Promise((resolve, reject) => {
      const id = nextId++
      pending.set(id, { resolve, reject })
      websocket.send(JSON.stringify({ id, method, params }))
    })
  const evaluate = async (expression) => {
    const response = await send('Runtime.evaluate', {
      expression,
      awaitPromise: true,
      returnByValue: true,
    })
    if (response.exceptionDetails) {
      throw new Error(
        response.exceptionDetails.exception?.description ||
          response.exceptionDetails.text ||
          '页面脚本执行失败',
      )
    }
    return response.result.value
  }
  const waitForPage = async (expression, timeout = 15000) => {
    const started = Date.now()
    while (Date.now() - started < timeout) {
      if (await evaluate(expression)) return
      await sleep(100)
    }
    throw new Error(`等待页面状态超时：${expression}`)
  }

  await send('Page.enable')
  await send('Runtime.enable')
  await send('Emulation.setDeviceMetricsOverride', {
    width: 360,
    height: 800,
    deviceScaleFactor: 1,
    mobile: true,
  })
  await send('Browser.setDownloadBehavior', {
    behavior: 'allow',
    downloadPath: downloadDir,
  })
  await send('Page.addScriptToEvaluateOnNewDocument', {
    source: `
      localStorage.setItem('stepwhere_learner_id', ${JSON.stringify(learnerId)});
      localStorage.setItem('stepwhere_practice_v1', ${JSON.stringify(JSON.stringify(practiceState))});
    `,
  })

  await send('Page.navigate', { url: `${baseUrl}/#/log` })
  await waitForPage(
    `document.querySelectorAll('.mistake-type-card').length === 4 && document.querySelectorAll('.retest-row').length > 0`,
  )
  const mapState = await evaluate(`(() => ({
    counts: [...document.querySelectorAll('.mistake-type-card')].map((card) => ({
      type: card.querySelector('.muted')?.textContent.trim(),
      count: card.querySelector('strong')?.textContent.trim(),
    })),
    empty: Boolean(document.querySelector('.mistake-map-empty')),
    retestIds: [...document.querySelectorAll('.retest-row strong')].map((item) => item.textContent.trim()),
    variantText: [...document.querySelectorAll('.retest-row')].find((row) => row.textContent.includes('case_901'))?.innerText.replace(/\\s+/g, ' ').trim(),
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth,
  }))()`)

  await evaluate(
    `document.querySelector('.profile-transfer button').click(); true`,
  )
  let profileFile = null
  for (let attempt = 0; attempt < 50; attempt += 1) {
    const files = fs.readdirSync(downloadDir).filter((name) => !name.endsWith('.crdownload'))
    if (files.length) {
      profileFile = path.join(downloadDir, files[0])
      break
    }
    await sleep(100)
  }
  if (!profileFile) throw new Error('匿名档案下载未产出文件')
  const exported = JSON.parse(fs.readFileSync(profileFile, 'utf8'))
  if (
    JSON.stringify(Object.keys(exported).sort()) !==
      JSON.stringify(['exported_at', 'format', 'learner_id', 'practice']) ||
    exported.learner_id !== learnerId
  ) {
    throw new Error(`匿名档案导出结构不符：${JSON.stringify(exported)}`)
  }

  await evaluate(`localStorage.setItem('stepwhere_practice_v1', '{"version":1,"activeCaseId":"","records":{}}'); true`)
  const pasteProfile = async (text) => {
    await evaluate(`(() => {
      const area = document.querySelector('.profile-transfer textarea')
      area.value = ${JSON.stringify(text)}
      area.dispatchEvent(new Event('input', { bubbles: true }))
      return true
    })()`)
    await evaluate(`(() => {
      const button = [...document.querySelectorAll('.profile-transfer button')]
        .find((item) => item.textContent.trim() === '导入粘贴内容')
      button.click()
      return true
    })()`)
  }

  await pasteProfile(JSON.stringify(exported))
  await waitForPage(
    `document.querySelector('.profile-transfer .profile-status')?.textContent.includes('已导入匿名档案')`,
  )
  const roundtrip = await evaluate(`(() => ({
    learner: localStorage.getItem('stepwhere_learner_id'),
    practice: JSON.parse(localStorage.getItem('stepwhere_practice_v1')),
  }))()`)

  const different = {
    ...exported,
    learner_id: 'anon_fedcba9876',
  }
  await pasteProfile(JSON.stringify(different))
  await waitForPage(`Boolean(document.querySelector('.profile-confirmation'))`)
  const confirmState = await evaluate(`(() => ({
    text: document.querySelector('.profile-confirmation').innerText.replace(/\\s+/g, ' ').trim(),
    learnerBeforeConfirm: localStorage.getItem('stepwhere_learner_id'),
  }))()`)
  await evaluate(`(() => {
    const button = [...document.querySelectorAll('.profile-confirmation button')]
      .find((item) => item.textContent.trim() === '取消')
    button.click()
    return true
  })()`)
  await waitForPage(`!document.querySelector('.profile-confirmation')`)
  const learnerAfterCancel = await evaluate(
    `localStorage.getItem('stepwhere_learner_id')`,
  )
  await pasteProfile(JSON.stringify(different))
  await waitForPage(`Boolean(document.querySelector('.profile-confirmation'))`)
  await evaluate(
    `document.querySelector('.profile-confirmation .danger').click(); true`,
  )
  await waitForPage(
    `localStorage.getItem('stepwhere_learner_id') === 'anon_fedcba9876'`,
  )
  await waitForPage(
    `document.body.innerText.includes('匿名学习者 anon_fedcba9876') && Boolean(document.querySelector('.mistake-map-empty'))`,
  )
  const importedState = await evaluate(`(() => ({
    learner: localStorage.getItem('stepwhere_learner_id'),
    practiceVersion: JSON.parse(localStorage.getItem('stepwhere_practice_v1')).version,
    emptyMapText: document.querySelector('.mistake-map-empty')?.textContent.trim(),
  }))()`)

  await evaluate(`location.hash = '#/practice?case=case_904'; true`)
  await waitForPage(
    `document.querySelector('.practice-case-button.active')?.textContent.trim().startsWith('904')`,
  )
  const practiceStateResult = await evaluate(`(() => ({
    active: document.querySelector('.practice-case-button.active')?.textContent.replace(/\\s+/g, ' ').trim(),
    verifyLabel: [...document.querySelectorAll('.practice-stats .muted')].some((item) => item.textContent.trim() === '验证通过'),
    preservedRecords: Object.keys(JSON.parse(localStorage.getItem('stepwhere_practice_v1')).records).sort(),
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth,
  }))()`)

  await evaluate(
    `location.hash = '#/retry?attempt=${retryAttempt.attempt.attempt_id}&k=2'; true`,
  )
  await waitForPage(
    `document.querySelectorAll('.practice-page .editor-row textarea').length === 0 && document.querySelectorAll('.editor-row textarea').length >= 2`,
  )
  await evaluate(`(() => {
    const area = document.querySelector('.editor-row textarea')
    area.value = area.value + '（改写）'
    area.dispatchEvent(new Event('input', { bubbles: true }))
    return true
  })()`)
  await evaluate(`(() => {
    const button = [...document.querySelectorAll('button')]
      .find((item) => item.textContent.trim() === '提交重写')
    button.click()
    return true
  })()`)
  await waitForPage(`document.querySelectorAll('.rewrite-diff-row').length === 4`)
  const diffState = await evaluate(`(() => ({
    labels: [...document.querySelectorAll('.rewrite-diff-row .badge')].map((item) => item.textContent.trim()),
    changedCount: document.querySelectorAll('.rewrite-diff-row.diff-changed').length,
    containsReference: document.querySelector('.rewrite-diff-card').innerText.includes('用泰勒展开'),
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth,
  }))()`)

  await evaluate(`location.hash = '#/workbench'; true`)
  await waitForPage(
    `document.querySelectorAll('.workbench-page select option').length >= 20 && Boolean(document.querySelector('.workbench-page textarea'))`,
  )
  await evaluate(`(() => {
    const area = document.querySelector('.workbench-page textarea')
    area.value = ${JSON.stringify(case001.student_raw_input)}
    area.dispatchEvent(new Event('input', { bubbles: true }))
    const button = [...document.querySelectorAll('.workbench-page button')]
      .find((item) => item.textContent.trim() === '切分步骤')
    button.click()
    return true
  })()`)
  await waitForPage(
    `document.querySelectorAll('.workbench-page .editor-row textarea').length === 4`,
  )
  await evaluate(`(() => {
    const button = [...document.querySelectorAll('.workbench-page button')]
      .find((item) => item.textContent.trim() === '确认步骤并定位首错')
    button.click()
    return true
  })()`)
  await waitForPage(
    `document.querySelector('.workbench-diagnosis')?.innerText.includes('第 2 步')`,
  )
  await evaluate(`(() => {
    const button = [...document.querySelectorAll('.workbench-page button')]
      .find((item) => item.textContent.trim().startsWith('开始重写第'))
    button.click()
    return true
  })()`)
  await waitForPage(
    `[...document.querySelectorAll('.workbench-page .card')].some((card) => card.querySelector('h3')?.textContent.startsWith('重写第') && card.querySelectorAll('.editor-row textarea').length === 3)`,
  )
  await evaluate(`(() => {
    const values = ${JSON.stringify(
      case001.reference_steps.map((step) => step.content).slice(1),
    )}
    const card = [...document.querySelectorAll('.workbench-page .card')]
      .find((item) => item.querySelector('h3')?.textContent.startsWith('重写第'))
    const areas = [...card.querySelectorAll('.editor-row textarea')]
    areas.forEach((area, index) => {
      area.value = values[index]
      area.dispatchEvent(new Event('input', { bubbles: true }))
    })
    const button = [...document.querySelectorAll('.workbench-page button')]
      .find((item) => item.textContent.trim() === '提交重写')
    button.click()
    return true
  })()`)
  await waitForPage(
    `document.querySelector('.workbench-page')?.innerText.includes('重写结果：correct')`,
  )
  await evaluate(`(() => {
    const button = [...document.querySelectorAll('.workbench-page button')]
      .find((item) => item.textContent.trim() === '分配变式')
    if (button) button.click()
    return true
  })()`)
  await sleep(500)
  const workbenchState = await evaluate(`(() => ({
    diagnosisShown: Boolean(document.querySelector('.workbench-diagnosis')),
    resultCorrect: document.querySelector('.workbench-page')?.innerText.includes('重写结果：correct'),
    variantShown: Boolean(document.querySelector('.workbench-page .variant-card')),
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth,
  }))()`)

  if (
    !mapState.counts.some((item) => item.type === '概念' && item.count === '1') ||
    mapState.empty ||
    !mapState.retestIds.includes('case_901') ||
    mapState.retestIds.includes('case_902') ||
    !mapState.variantText?.includes('变式进行中')
  ) {
    throw new Error(`错因地图/复测断言失败：${JSON.stringify(mapState)}`)
  }
  if (
    roundtrip.learner !== learnerId ||
    !roundtrip.practice.records.case_901 ||
    confirmState.learnerBeforeConfirm !== learnerId ||
    learnerAfterCancel !== learnerId ||
    importedState.learner !== 'anon_fedcba9876'
  ) {
    throw new Error('匿名档案 roundtrip 或二次确认失败')
  }
  if (
    !practiceStateResult.verifyLabel ||
    !practiceStateResult.preservedRecords.includes('case_901')
  ) {
    throw new Error(`practice 查询参数/标签断言失败：${JSON.stringify(practiceStateResult)}`)
  }
  if (
    JSON.stringify(diffState.labels) !==
      JSON.stringify(['未改', '已改', '未改', '未改']) ||
    diffState.changedCount !== 1 ||
    diffState.containsReference
  ) {
    throw new Error(`重写 diff 断言失败：${JSON.stringify(diffState)}`)
  }
  if (
    !workbenchState.diagnosisShown ||
    !workbenchState.resultCorrect ||
    workbenchState.scrollWidth > workbenchState.innerWidth
  ) {
    throw new Error(`workbench 断言失败：${JSON.stringify(workbenchState)}`)
  }
  if (
    [mapState, practiceStateResult, diffState].some(
      (state) => state.scrollWidth > state.innerWidth,
    )
  ) {
    throw new Error('360px 页面出现横向溢出')
  }
  if (consoleErrors.length) {
    throw new Error(`页面出现 console error：${consoleErrors.join(' | ')}`)
  }

  console.log(
    JSON.stringify(
      {
        viewport: '360x800',
        mistakeMap: mapState,
        profile: {
          exportedKeys: Object.keys(exported),
          roundtripLearner: roundtrip.learner,
          roundtripRecordCount: Object.keys(roundtrip.practice.records).length,
          confirmationShown: true,
          learnerAfterCancel,
          learnerAfterConfirm: importedState.learner,
          emptyMapText: importedState.emptyMapText,
        },
        practice: practiceStateResult,
        rewriteDiff: diffState,
        workbench: workbenchState,
        consoleErrors,
      },
      null,
      2,
    ),
  )
  await send('Browser.close')
} finally {
  try {
    if (websocket?.readyState === 1) websocket.close()
  } catch {
    // Ignore cleanup failures.
  }
  try {
    server.kill()
  } catch {
    // Ignore cleanup failures.
  }
  try {
    chrome.kill()
  } catch {
    // Ignore cleanup failures.
  }
  await sleep(500)
  try {
    fs.rmSync(temporaryRoot, {
      recursive: true,
      force: true,
      maxRetries: 3,
      retryDelay: 150,
    })
  } catch {
    // Temporary data outside the repository may remain briefly on Windows.
  }
}
