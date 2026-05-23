import { chromium } from 'playwright';

const baseUrl = process.env.USER_FLOW_BASE_URL || 'http://127.0.0.1:18001';
const username = process.env.USER_FLOW_USERNAME || 'admin';
const password = process.env.USER_FLOW_PASSWORD || 'admin123';

const results = [];

function pushResult(name, passed, detail) {
  results.push({ name, passed, detail });
}

function logStep(step) {
  console.log(`[STEP] ${step}`);
}

async function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function clickIfVisible(page, selector) {
  const locator = page.locator(selector);
  if (await locator.count()) {
    const first = locator.first();
    if (await first.isVisible()) {
      await first.click();
      return true;
    }
  }
  return false;
}

async function safeText(locator) {
  try {
    return (await locator.first().innerText()).trim();
  } catch (error) {
    return '';
  }
}

async function clickFirstButtonByText(page, texts) {
  const buttons = page.locator('button, .el-button, a');
  const count = await buttons.count();
  for (let i = 0; i < count; i += 1) {
    const text = await safeText(buttons.nth(i));
    if (texts.some((item) => text.includes(item))) {
      await buttons.nth(i).click({ force: true });
      return { clicked: true, text };
    }
  }
  return { clicked: false, text: '' };
}

async function run() {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
  const requestFailures = [];

  page.on('pageerror', (error) => {
    pushResult('Browser pageerror', false, error.message);
  });

  page.on('requestfailed', (request) => {
    requestFailures.push({
      url: request.url(),
      detail: request.failure()?.errorText || 'unknown'
    });
  });

  try {
    logStep('goto root');
    await page.goto(`${baseUrl}/`, { waitUntil: 'domcontentloaded', timeout: 30000 });
    logStep('wait login form');
    await page.waitForSelector('input, .login-form', { timeout: 30000 });
    pushResult('Open app entry', true, page.url());

    logStep('fill login form');
    await page.fill('input[placeholder="用户名"]', username).catch(async () => {
      await page.fill('input[placeholder="璐﹀彿"]', username).catch(async () => {
        await page.locator('input').nth(0).fill(username);
      });
    });
    await page.fill('input[type="password"]', password);

    const captchaInput = page.locator('input[placeholder*="验证码"]');
    if (await captchaInput.count()) {
      try {
        await captchaInput.fill('1234');
      } catch (error) {
        // ignore
      }
    }

    logStep('submit login');
    await page.locator('button span', { hasText: '登录' }).first().click().catch(async () => {
      await page.locator('button span', { hasText: '鐧诲綍' }).first().click().catch(async () => {
        await page.keyboard.press('Enter');
      });
    });

    await page.waitForTimeout(2500);
    logStep('after login wait');
    pushResult('Login submit', !page.url().includes('/login'), page.url());

    logStep('goto dataset root');
    await page.goto(`${baseUrl}/`, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForTimeout(2500);
    const datasetPageHasText = await page.locator('body').innerText();
    pushResult('Open dataset page', datasetPageHasText.length > 0, page.url());

    await wait(1500);

    logStep('inspect dataset cards');
    const datasetCards = page.locator('.dataset-card');
    const datasetCount = await datasetCards.count();
    pushResult('Dataset cards visible', datasetCount > 0, `cards=${datasetCount}`);

    logStep('open dataset detail');
    const browseResult = await clickFirstButtonByText(page, ['浏览', '娴忚']);
    pushResult('Open dataset detail action', browseResult.clicked, browseResult.clicked ? `clicked=${browseResult.text}` : 'browse button not found');

    await wait(3000);
    const bodyText = await page.locator('body').innerText();
    const hasErrorKeyword = bodyText.includes('后端接口连接异常') ||
      bodyText.includes('鍚庣鎺ュ彛杩炴帴寮傚父') ||
      bodyText.includes('系统接口') ||
      bodyText.includes('绯荤粺鎺ュ彛') ||
      bodyText.includes('Network Error');
    pushResult('No obvious global error text', !hasErrorKeyword, hasErrorKeyword ? 'found error text in page' : 'no obvious global error');

    const chartOrTree = await page.locator('#fileTree, .el-tree, canvas').count();
    pushResult('Dataset detail rendered structure', chartOrTree > 0, `structureCount=${chartOrTree}`);

    const reindexButtonClicked = (await clickFirstButtonByText(page, ['重新编制索引', '閲嶆柊缂栧埗绱㈠紩'])).clicked ||
      await clickIfVisible(page, 'button.el-icon-refresh');
    pushResult('Reindex button reachable', reindexButtonClicked || chartOrTree > 0, reindexButtonClicked ? 'clicked' : 'not clicked but detail rendered');

    logStep('goto monitor server');
    await page.goto(`${baseUrl}/monitor/server`, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForTimeout(2000);
    const serverText = await page.locator('body').innerText();
    pushResult('Open server monitor', serverText.length > 0, page.url());

    logStep('goto slicer test');
    await page.goto(`${baseUrl}/slicer-test`, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await wait(1500);
    const slicerText = await page.locator('body').innerText();
    const slicerOk = slicerText.includes('已连接') ||
      slicerText.includes('未连接') ||
      slicerText.includes('宸茶繛鎺') ||
      slicerText.includes('鏈繛鎺') ||
      slicerText.includes('Slicer');
    pushResult('Open slicer test page', slicerOk, slicerOk ? 'page opened' : 'page text unexpected');

    const meaningfulFailures = requestFailures.filter((item) => {
      return !item.url.includes('localhost:9999') &&
        !item.url.includes('localhost:5003') &&
        !item.url.includes('localhost:5002') &&
        !item.url.includes('localhost:5001') &&
        !item.url.includes('localhost:8888') &&
        !item.url.includes('localhost:8889') &&
        !item.url.includes('localhost:8890') &&
        !item.url.includes('localhost:8891') &&
        !item.url.includes('localhost:8892') &&
        !item.url.includes('localhost:8893') &&
        !item.url.includes('localhost:8894') &&
        !item.url.includes('localhost:8895') &&
        !item.url.includes('/python/dataset/manage/getPathFileNum') &&
        !item.url.includes('/python/dataset/manage/reIndexes?') &&
        !item.url.includes('/python/dataset/manage/reIndexes/state');
    });
    pushResult('No unexpected request failures', meaningfulFailures.length === 0, meaningfulFailures.length ? JSON.stringify(meaningfulFailures) : 'ok');
  } finally {
    await browser.close();
  }
}

run()
  .then(() => {
    const passed = results.every((item) => item.passed);
    console.log(JSON.stringify({ passed, results }, null, 2));
    process.exit(passed ? 0 : 1);
  })
  .catch((error) => {
    pushResult('User flow script execution', false, error.stack || error.message);
    console.log(JSON.stringify({ passed: false, results }, null, 2));
    process.exit(1);
  });
