<template>
  <div class="app-container">
    <h2>数据工作流</h2>
    <p>选择数据集以导入影像、提取特征、运行统计和下载结果。</p>
    <el-alert v-if="error" :title="error" type="error" :closable="false" />
    <el-select v-model="datasetId" placeholder="请选择数据集" style="min-width: 300px">
      <el-option v-for="item in datasets" :key="item.id" :label="item.name" :value="String(item.id)" />
    </el-select>
    <router-link to="/data/view" style="margin-left: 12px">数据集管理与标注</router-link>
    <router-link v-if="initialTab === 'analysis' || initialTab === 'extraction'" to="/feature/history" style="margin-left: 12px">历史任务</router-link>
    <workflow-panel v-if="dataset" :key="datasetId" :dataset="dataset" :initial-tab="initialTab" />
  </div>
</template>

<script>
import { listDataSet } from '@/api/dataSet/dataSet'
import WorkflowPanel from '@/components/Workflow/WorkflowPanel.vue'

export default {
  name: 'WorkflowWorkspace',
  components: { WorkflowPanel },
  props: { initialTab: { type: String, default: 'import' } },
  data() { return { datasets: [], datasetId: '', error: '' } },
  computed: { dataset() { return this.datasets.find(item => String(item.id) === this.datasetId) } },
  async mounted() {
    try {
      this.datasets = (await listDataSet()).data || []
      const wanted = String(this.$route.query.datasetId || '')
      this.datasetId = this.datasets.some(item => String(item.id) === wanted) ? wanted : String((this.datasets[0] || {}).id || '')
    } catch (err) { this.error = err.message }
  }
}
</script>
