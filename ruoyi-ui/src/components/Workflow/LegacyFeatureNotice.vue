<template>
  <div class="legacy-feature-notice">
    <el-card shadow="never">
      <div slot="header" class="notice-header">
        <span>历史功能入口</span>
        <el-tag size="mini" type="warning">已迁移</el-tag>
      </div>
      <p class="notice-title">该页面保留用于兼容旧书签和旧流程。</p>
      <p class="notice-text">新的任务提交、进度查看和结果下载已统一到“数据工作流”，旧页面不再重复提交任务。</p>
      <div class="notice-actions">
        <el-button type="primary" size="small" @click="openWorkflow">进入数据工作流</el-button>
        <el-button size="small" @click="goBack">返回上一页</el-button>
      </div>
    </el-card>
  </div>
</template>

<script>
export default {
  name: 'LegacyFeatureNotice',
  props: {
    target: { type: String, default: '/feature/extraction' },
    targetTab: { type: String, default: 'extraction' }
  },
  methods: {
    openWorkflow() {
      const query = {}
      if (this.$route.query.datasetId) query.datasetId = this.$route.query.datasetId
      if (this.targetTab) query.tab = this.targetTab
      this.$router.replace({ path: this.target, query })
    },
    goBack() {
      if (window.history.length > 1) this.$router.go(-1)
      else this.openWorkflow()
    }
  }
}
</script>

<style scoped>
.legacy-feature-notice { max-width: 860px; margin: 48px auto; padding: 0 24px; }
.notice-header { display: flex; align-items: center; justify-content: space-between; }
.notice-title { color: #303133; font-size: 16px; margin: 8px 0 12px; }
.notice-text { color: #606266; line-height: 1.8; }
.notice-actions { margin-top: 24px; }
</style>
