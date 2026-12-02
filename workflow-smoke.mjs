import { chromium } from 'playwright'
import assert from 'node:assert/strict'
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'

const root = process.env.ECHOLINK_TEST_ROOT
const prefix = process.env.ECHOLINK_TEST_CASE_PREFIX
const base = process.env.ECHOLINK_TEST_WEB
const browser = await chromium.launch({ headless: true })
const page = await browser.newPage({ viewport: { width: 1500, height: 1050 } })
page.setDefaultTimeout(20000)
const log = []
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms))

async function api(url, options = {}) {
  const r = await page.evaluate(async ({url, options}) => {
    const token = document.cookie.split('; ').find(c => c.startsWith('Admin-Token='))?.split('=').slice(1).join('=')
    let body
    const headers = options.anon ? {} : {Authorization: `Bearer ${decodeURIComponent(token || '')}`}
    if (options.files) {
      body = new FormData()
      for (const [k,v] of Object.entries(options.body)) body.append(k,v)
      for (const b of options.files) body.append('files', new Blob([Uint8Array.from(atob(b.base64), c => c.charCodeAt(0))], {type:'image/png'}), b.name)
    } else if (options.body) {
      headers['Content-Type'] = 'application/json'
      body = JSON.stringify(options.body)
    }
    const res = await fetch(url, {method: options.method || 'GET', headers, body})
    if (options.file && res.ok) return {status:res.status, buffer:Array.from(new Uint8Array(await res.arrayBuffer()))}
    const text = await res.text()
    let json
    try { json = JSON.parse(text) } catch { json = {msg:text.slice(0,500)} }
    return {status:res.status, json}
  }, {url, options})
  if (options.expect) assert.equal(r.status, options.expect, JSON.stringify(r.json))
  else assert.ok(r.status < 300 && (r.buffer || r.json.code === 200 || r.json.success), `${url} ${JSON.stringify(r.json)}`)
  return r
}

try {
  await page.goto(base)
  await page.locator('input[placeholder="账号"]').fill('admin')
  await page.locator('input[type=password]').fill('admin123')
  await page.locator('.login-form button').first().click()
  await page.waitForURL(/\/data\/view/)
  const seed = (await api('/java-api/anaDataSet/list')).json.data.find(d => d.taskConfig?.classes?.length >= 2)
  assert.ok(seed, 'Demo class template missing')
  const name = `验收合成数据 ${prefix}`
  // Use the real authenticated Java create endpoint in the running browser.
  const created = (await api('/java-api/anaDataSet', {method:'POST', body:{name, taskConfigId:String(seed.taskConfigId || seed.taskConfig.id), saveType:'本地存储', share:false}})).json.data
  const ds = String(created.id)
  log.push({stage:'created_dataset', id:ds, name})
  const workflow = `/python/workflow/datasets/${ds}`
  const fixture = JSON.parse(await readFile(path.join(root,'fixture.json'),'utf8'))
  for (const c of fixture) {
    const files = await Promise.all(c.names.map(async name => ({name,base64:(await readFile(path.join(root,name))).toString('base64')})))
    const r = await api(`${workflow}/import`, {method:'POST', body:{class_id:String(seed.taskConfig.classes[c.group].id), case_index:c.case, modality:'US'}, files})
    assert.equal(r.json.data.imported.length, files.length)
  }
  log.push({stage:'imported', cases:fixture.length, images:7})
  await api(`/python/dataset/manage/reIndexes?datasetId=${ds}`)
  let indexReady = false
  for (let i=0;i<30;i++) {
    const idx = (await api(`/python/dataset/manage/indexes?datasetId=${ds}`)).json.data
    if (idx.case === 6 && idx.image === 7) { indexReady = true; break }
    await sleep(500)
  }
  assert.ok(indexReady, 'Rebuilt index did not contain all imported images')
  log.push({stage:'indexed'})
  const rows = (await api(`${workflow}/images`)).json.data
  assert.equal(rows.length,7)
  assert.equal(rows.filter(r=>r.has_mask).length,0)
  const request = {dataset_id:ds, items:rows.map(r=>({relative_path:r.relative_path}))}
  await api('/python/api/annotation/batch',{method:'POST',body:request,anon:true,expect:401})
  const queued = await api('/python/api/annotation/batch',{method:'POST',body:request})
  assert.equal(queued.status,202)
  assert.equal(queued.json.accepted,7)
  let native
  for (let i=0;i<175;i++) {
    native = await readFile(path.join(root,'native-result.json'),'utf8').then(JSON.parse).catch(()=>null)
    if (native) break
    await sleep(1000)
  }
  assert.ok(native?.passed, JSON.stringify(native))
  assert.equal(native.processed.length,7)
  assert.equal((await api(`${workflow}/images`)).json.data.filter(r=>r.has_mask).length,7)
  log.push({stage:'annotated',files:native.processed})

  async function runJob(body, expected='completed') {
    const job = (await api(`${workflow}/jobs`,{method:'POST',body})).json.data
    for (let i=0;i<100;i++) {
      const j = (await api(`${workflow}/jobs`)).json.data.find(r=>r.id===job.id)
      if (j && ['completed','failed'].includes(j.status)) {
        assert.equal(j.status,expected,JSON.stringify(j))
        log.push({stage:body.kind,method:body.method,state:j.status,artifacts:j.artifacts})
        return j
      }
      await sleep(650)
    }
    throw Error(`Timed out waiting for ${body.kind}`)
  }
  const ids = rows.map(row => row.image_id)
  const basic = await runJob({kind:'extraction',method:'basic',image_ids:ids})
  const rad = await runJob({kind:'extraction',method:'radiomics',image_ids:ids})
  const stats = await runJob({kind:'analysis',source_job:rad.id})
  const report = await runJob({kind:'report',source_job:stats.id,title:'合成样例统计验收',notes:'QA <script>alert(1)</script>'})
  const zip = await runJob({kind:'export',image_ids:ids})
  const failureSample = await runJob({kind:'extraction',method:'basic',image_ids:[ids[0]]})
  await runJob({kind:'analysis',source_job:failureSample.id},'failed')
  for (const [job,file,dest] of [[basic,'features.csv','basic.csv'],[rad,'features.csv','radiomics.csv'],[stats,'statistics.csv','statistics.csv'],[stats,'case_features.csv','case_features.csv'],[stats,'group_plot.png','group_plot.png'],[report,'analysis-report.html','analysis-report.html'],[zip,'dataset.zip','dataset.zip']]) {
    const route = `${workflow}/jobs/${job.id}/files/${file}`
    const item = await api(route,{file:true})
    await writeFile(path.join(root,dest),Buffer.from(item.buffer))
    await api(route,{anon:true,expect:401})
  }
  const basicCsv = await readFile(path.join(root,'basic.csv'),'utf8')
  const radCsv = await readFile(path.join(root,'radiomics.csv'),'utf8')
  assert.ok(basicCsv.includes('area_pixels') && radCsv.includes('original_firstorder'))
  assert.equal(basicCsv.trim().split('\n').length,8)
  assert.equal(radCsv.trim().split('\n').length,8)
  assert.equal((await readFile(path.join(root,'case_features.csv'),'utf8')).trim().split('\n').length,7)
  assert.ok((await readFile(path.join(root,'analysis-report.html'),'utf8')).includes('&lt;script&gt;alert(1)&lt;/script&gt;'))
  await page.goto(`${base}/feature/view?datasetId=${ds}`)
  await page.getByText('R 统计分析', {exact:true}).waitFor()
  await page.getByText('下载 statistics.csv', {exact:true}).waitFor()
  const statRow = page.locator('tr').filter({hasText:'下载 statistics.csv'}).first()
  await statRow.getByText('预览', {exact:true}).first().click()
  await page.locator('.el-dialog').filter({hasText:'结果预览'}).locator('pre').waitFor()
  log.push({stage:'browser_result_preview',passed:true})
  await writeFile(path.join(root,'workflow-result.json'), JSON.stringify({passed:true, log},null,2))
  console.log(JSON.stringify({passed:true,log},null,2))
} catch (e) {
  await writeFile(path.join(root,'workflow-result.json'), JSON.stringify({passed:false,log,error:e.stack},null,2))
  console.error(e)
  process.exitCode = 1
} finally { await browser.close() }
