<template>
  <section v-if="dataset && dataset.id" class="workflow-panel">
    <el-alert v-if="error" :title="error" type="error" show-icon :closable="false" />
    <el-tabs v-model="tab">
      <el-tab-pane label="影像导入" name="import">
        <p>把 PNG / JPEG 图像导入指定类别和案例。导入后重建索引，即可在数据集文件树中发起标注。</p>
        <el-form :inline="true" @submit.native.prevent="upload">
          <el-form-item label="类别">
            <el-select v-model="importForm.classId" placeholder="请选择类别" size="small">
              <el-option v-for="item in classes" :key="item.id" :label="item.name" :value="String(item.id)" />
            </el-select>
          </el-form-item>
          <el-form-item label="案例编号"><el-input v-model="importForm.caseIndex" maxlength="64" size="small" placeholder="例如 TEST_001" /></el-form-item>
          <el-form-item label="模态">
            <el-select v-model="importForm.modality" size="small"><el-option v-for="mode in ['US','CEUS','PARA']" :key="mode" :label="mode" :value="mode" /></el-select>
          </el-form-item>
          <el-form-item><input ref="fileInput" type="file" accept="image/png,image/jpeg" multiple @change="chooseFiles"></el-form-item>
          <el-form-item><el-button type="primary" size="small" :loading="busy" native-type="submit">导入图像</el-button></el-form-item>
        </el-form>
      </el-tab-pane>
      <el-tab-pane label="特征提取与数据导出" name="extraction">
        <div class="workflow-toolbar">
          <el-button size="small" @click="refresh">刷新影像和任务</el-button>
          <el-button size="small" :loading="busy" @click="rebuildIndex">重建影像索引</el-button>
          <el-select v-model="method" size="small">
            <el-option label="基础特征" value="basic" /><el-option label="PyRadiomics" value="radiomics" />
          </el-select>
          <el-button size="small" type="primary" :disabled="!selected.length || selected.some(row => !row.has_mask)" :loading="busy" @click="submit('extraction')">提取所选影像特征</el-button>
          <el-button size="small" :disabled="!selected.length" :loading="busy" @click="submit('export')">导出所选图像与掩膜</el-button>
        </div>
        <el-table :data="images" row-key="image_id" max-height="420" @selection-change="selected = $event">
          <el-table-column type="selection" width="55" />
          <el-table-column label="案例" prop="case_index" min-width="120" />
          <el-table-column label="类别" prop="group" min-width="120" />
          <el-table-column label="模态" prop="modality" width="80" />
          <el-table-column label="图像" prop="filename" min-width="140" />
          <el-table-column label="掩膜" width="95"><template slot-scope="scope"><el-tag :type="scope.row.has_mask ? 'success' : 'info'">{{ scope.row.has_mask ? '已保存' : '无' }}</el-tag></template></el-table-column>
        </el-table>
      </el-tab-pane>
      <el-tab-pane label="R 统计分析" name="analysis">
        <p>按案例汇总影像特征，再按类别比较。每组至少需要 3 个不同案例。运行后在下方预览或下载结果。</p>
        <el-select v-model="featureJob" placeholder="请选择已完成的特征任务" size="small" style="width: 300px">
          <el-option v-for="job in completed('extraction')" :key="job.id" :label="jobLabel(job)" :value="job.id" />
        </el-select>
        <el-button type="primary" size="small" :disabled="!featureJob" :loading="busy" @click="submit('analysis')">开始统计分析</el-button>
      </el-tab-pane>
      <el-tab-pane label="统计报告" name="report">
        <p>基于已完成的统计结果生成可下载的 HTML 草稿，不用于临床诊断。</p>
        <el-form label-width="70px" size="small">
          <el-form-item label="统计任务"><el-select v-model="analysisJob" placeholder="请选择统计任务" style="width: 300px">
            <el-option v-for="job in completed('analysis')" :key="job.id" :label="jobLabel(job)" :value="job.id" />
          </el-select></el-form-item>
          <el-form-item label="标题"><el-input v-model="reportForm.title" maxlength="120" /></el-form-item>
          <el-form-item label="备注"><el-input v-model="reportForm.notes" maxlength="4000" type="textarea" /></el-form-item>
          <el-form-item><el-button type="primary" :disabled="!analysisJob" :loading="busy" @click="submit('report')">生成统计报告草稿</el-button></el-form-item>
        </el-form>
      </el-tab-pane>
    </el-tabs>
    <h3>任务与结果</h3>
    <el-table :data="jobs" row-key="id" max-height="400">
      <el-table-column label="任务" min-width="155"><template slot-scope="scope">{{ jobLabel(scope.row) }}</template></el-table-column>
      <el-table-column label="状态" min-width="200"><template slot-scope="scope">
        <span :class="{ 'workflow-failed': scope.row.status === 'failed' }">{{ labels[scope.row.status] }}</span>
        <el-progress v-if="scope.row.status === 'running'" :percentage="scope.row.progress" :stroke-width="6" />
        <div v-if="scope.row.error" class="workflow-failed">{{ scope.row.error }}</div>
      </template></el-table-column>
      <el-table-column label="结果" min-width="295"><template slot-scope="scope">
        <div v-for="file in scope.row.artifacts" :key="file">
          <el-button size="mini" type="text" @click="download(scope.row, file)">下载 {{ file }}</el-button>
          <el-button v-if="/\.(csv|png)$/.test(file)" size="mini" type="text" @click="preview(scope.row, file)">预览</el-button>
        </div>
      </template></el-table-column>
    </el-table>
    <el-dialog :visible.sync="previewOpen" title="结果预览" append-to-body @closed="clearPreview">
      <img v-if="previewImage" :src="previewImage" alt="统计分组图" style="max-width: 100%">
      <pre v-else style="overflow: auto; max-height: 450px">{{ previewText }}</pre>
    </el-dialog>
  </section>
</template>

<script>
import { saveAs } from 'file-saver'
import { workflowRequest } from '@/api/workflow'

export default {
  name: 'WorkflowPanel',
  props: { dataset: { type: Object, required: true }, initialTab: { type: String, default: 'import' } },
  data() {
    return {
      tab: this.initialTab, importForm: { classId: '', caseIndex: '', modality: 'US' }, files: [], error: '', busy: false,
      images: [], jobs: [], selected: [], method: 'basic', featureJob: '', analysisJob: '',
      reportForm: { title: 'EchoLink 统计分析报告', notes: '' }, previewOpen: false, previewImage: '', previewText: '',
      labels: { queued: '排队中', running: '运行中', completed: '已完成', failed: '失败' }
    }
  },
  computed: {
    classes() { return (this.dataset.taskConfig || {}).classes || [] }
  },
  mounted() {
    this.refresh()
    this.timer = setInterval(() => {
      if (this.jobs.some(job => ['queued', 'running'].includes(job.status))) this.refreshJobs()
    }, 1300)
  },
  beforeDestroy() { clearInterval(this.timer); this.clearPreview() },
  methods: {
    async refresh() {
      try {
        this.error = ''
        this.images = await workflowRequest(this.dataset.id, 'images')
        await this.refreshJobs()
      } catch (err) { this.error = err.message }
    },
    async refreshJobs() {
      try { this.jobs = await workflowRequest(this.dataset.id, 'jobs') } catch (err) { this.error = err.message }
    },
    completed(kind) { return this.jobs.filter(job => job.status === 'completed' && job.kind === kind) },
    jobLabel(job) {
      const names = { extraction: job.method === 'radiomics' ? 'PyRadiomics' : '基础特征', analysis: 'R 统计', report: '统计报告', export: '数据导出' }
      return `${names[job.kind]} · ${new Date(job.created_at * 1000).toLocaleString()}`
    },
    chooseFiles(event) { this.files = Array.from(event.target.files) },
    async upload() {
      this.error = ''
      this.busy = true
      try {
        const form = new FormData()
        form.append('class_id', this.importForm.classId)
        form.append('case_index', this.importForm.caseIndex)
        form.append('modality', this.importForm.modality)
        for (const file of this.files) form.append('files', file)
        const result = await workflowRequest(this.dataset.id, 'import', { method: 'POST', body: form })
        this.$message.success(`已导入 ${result.imported.length} 张图像。请重建数据集索引。`)
        this.files = []
        this.$refs.fileInput.value = ''
        await this.refresh()
      } catch (err) { this.error = err.message } finally { this.busy = false }
    },
    async rebuildIndex() {
      this.error = ''
      this.busy = true
      try {
        const result = await workflowRequest(this.dataset.id, 'index', { method: 'POST' })
        this.$message.success(`已登记 ${result.registered} 张影像`)
        await this.refresh()
      } catch (err) { this.error = err.message } finally { this.busy = false }
    },
    async submit(kind) {
      this.error = ''
      this.busy = true
      try {
        const body = { kind }
        if (kind === 'extraction' || kind === 'export') body.image_ids = this.selected.map(row => row.image_id)
        if (kind === 'extraction') body.method = this.method
        if (kind === 'analysis') body.source_job = this.featureJob
        if (kind === 'report') Object.assign(body, this.reportForm, { source_job: this.analysisJob })
        await workflowRequest(this.dataset.id, 'jobs', { method: 'POST', body })
        await this.refreshJobs()
      } catch (err) { this.error = err.message } finally { this.busy = false }
    },
    filePath(job, file) { return `jobs/${job.id}/files/${encodeURIComponent(file)}` },
    async download(job, file) {
      try { saveAs(await workflowRequest(this.dataset.id, this.filePath(job, file), { blob: true }), file) } catch (err) { this.error = err.message }
    },
    async preview(job, file) {
      try {
        this.clearPreview()
        const path = `${this.filePath(job, file)}?preview=1`
        if (file.endsWith('.png')) this.previewImage = URL.createObjectURL(await workflowRequest(this.dataset.id, path, { blob: true }))
        else this.previewText = await workflowRequest(this.dataset.id, path)
        this.previewOpen = true
      } catch (err) { this.error = err.message }
    },
    clearPreview() {
      if (this.previewImage) URL.revokeObjectURL(this.previewImage)
      this.previewImage = ''
      this.previewText = ''
    }
  }
}
</script>

<style scoped>
.workflow-panel { padding: 8px 0; }
.workflow-toolbar { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }
.workflow-failed { color: #f56c6c; }
</style>
