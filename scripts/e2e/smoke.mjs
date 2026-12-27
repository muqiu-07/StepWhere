import { spawn } from 'node:child_process'
import fs from 'node:fs'
import net from 'node:net'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..')
const sleep = (milliseconds) => new Promise((resolve) => setTimeout(resolve, milliseconds))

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
      // The local process may still be starting.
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
  if (!found) {
    throw new Error('未找到 Chrome/Edge；可用 CHROME_PATH 指定浏览器路径')
  }
  return found
}

if (typeof WebSocket !== 'function') {
  throw new Error('当前 Node 不支持 WebSocket；请使用 Node 22+ 运行 E2E')
}

const serverPort = await freePort()
const cdpPort = await freePort()
const temporaryRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'stepwhere-e2e-'))
const profileDir = path.join(temporaryRoot, 'chrome-profile')
const databasePath = path.join(temporaryRoot, 'e2e.sqlite3')
fs.mkdirSync(profileDir, { recursive: true })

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

const chromePath = findChrome()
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
  chromePath,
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
  await waitForHttp(`http://127.0.0.1:${serverPort}/api/health`)
  await waitForHttp(`http://127.0.0.1:${cdpPort}/json/version`)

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
  await send('Page.navigate', {
    url: `http://127.0.0.1:${serverPort}/#/practice`,
  })
  await waitForPage(
    `document.querySelectorAll('.practice-case-button').length === 10 && Boolean(document.querySelector('.practice-question'))`,
  )

  await evaluate(`(() => {
    const button = [...document.querySelectorAll('.practice-question button')]
      .find((item) => item.textContent.trim() === '填入示例错例')
    button.click()
    return true
  })()`)
  await evaluate(`(() => {
    const button = [...document.querySelectorAll('.practice-question button')]
      .find((item) => item.textContent.trim() === '切分步骤')
    button.click()
    return true
  })()`)
  await waitForPage(
    `document.querySelectorAll('.practice-guess-chips button').length >= 2`,
  )
  await evaluate(
    `document.querySelectorAll('.practice-guess-chips button')[1].click(); true`,
  )
  await evaluate(`(() => {
    const button = [...document.querySelectorAll('.practice-question button')]
      .find((item) => item.textContent.trim() === '查看诊断')
    button.click()
    return true
  })()`)
  await waitForPage(`Boolean(document.querySelector('.practice-compare-grid'))`)
  const diagnosis = await evaluate(`(() => ({
    values: [...document.querySelectorAll('.practice-compare-grid strong')]
      .map((item) => item.textContent.trim()),
    verdict: document.querySelector('.practice-verdict')?.textContent.trim(),
  }))()`)

  await evaluate(`(() => {
    const button = [...document.querySelectorAll('.practice-question button')]
      .find((item) => item.textContent.trim().startsWith('重写第'))
    button.click()
    return true
  })()`)
  await waitForPage(
    `[...document.querySelectorAll('.practice-question button')].some((item) => item.textContent.trim() === '提交重写')`,
  )
  await evaluate(`(() => {
    const button = [...document.querySelectorAll('.practice-question button')]
      .find((item) => item.textContent.trim() === '提交重写')
    button.click()
    return true
  })()`)
  await waitForPage(`Boolean(document.querySelector('.practice-retry-result'))`)

  const finalState = await evaluate(`(() => ({
    retryResult: document.querySelector('.practice-retry-result')?.innerText
      .replace(/\\s+/g, ' ').trim(),
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth,
  }))()`)

  if (
    diagnosis.values.length !== 2 ||
    diagnosis.values[0] !== '第 2 步' ||
    diagnosis.values[1] !== '第 2 步' ||
    diagnosis.verdict !== '猜中'
  ) {
    throw new Error(`诊断对照断言失败：${JSON.stringify(diagnosis)}`)
  }
  if (!finalState.retryResult || !finalState.retryResult.includes('仍有错误')) {
    throw new Error(`重写结果断言失败：${JSON.stringify(finalState)}`)
  }
  if (finalState.scrollWidth > finalState.innerWidth) {
    throw new Error(`360px 页面出现横向溢出：${JSON.stringify(finalState)}`)
  }
  if (consoleErrors.length) {
    throw new Error(`页面出现 console error：${consoleErrors.join(' | ')}`)
  }

  console.log(
    JSON.stringify(
      {
        viewport: '360x800',
        practiceCases: 10,
        diagnosis,
        retryResult: finalState.retryResult,
        overflow: false,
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
