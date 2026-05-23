<template>
  <div class="annotated-feature-extraction">
    <el-card class="box-card">
      <div slot="header" class="clearfix">
        <span>基于标注的特征提取</span>
      </div>

      <!-- 数据集选择区域 -->
      <el-form :model="form" label-width="120px">
        <el-form-item label="数据集">
          <el-select v-model="form.datasetId" placeholder="请选择数据集" @change="onDatasetChange">
            <el-option
              v-for="dataset in datasets"
              :key="dataset.id"
              :label="dataset.name"
              :value="dataset.id">
            </el-option>
          </el-select>
        </el-form-item>

        <el-form-item label="模态">
          <el-select v-model="form.modality" placeholder="请选择模态">
            <el-option label="超声 (US)" value="US"></el-option>
            <el-option label="造影超声 (CEUS)" value="CEUS"></el-option>
            <el-option label="参数成像 (PARA)" value="PARA"></el-option>
          </el-select>
        </el-form-item>

        <el-form-item label="特征提取方法">
          <el-radio-group v-model="form.extractionMethod">
            <el-radio :label="0">Radiomics特征</el-radio>
            <el-radio :label="1">超声专用特征</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>

      <!-- 图像列表区域 -->
      <div v-if="imageList.length > 0" class="image-list-section">
        <h4>可用的已标注图像 ({{ selectedImages.length }}/{{ imageList.length }})</h4>

        <el-table
          :data="imageList"
          style="width: 100%"
          @selection-change="handleSelectionChange"
          max-height="400">
          <el-table-column type="selection" width="55"></el-table-column>
          <el-table-column prop="imagePath" label="图像路径" min-width="200"></el-table-column>
          <el-table-column prop="category" label="类别" width="80"></el-table-column>
          <el-table-column prop="case" label="案例" width="80"></el-table-column>
          <el-table-column label="标注状态" width="100">
            <template slot-scope="scope">
              <el-tag :type="scope.row.hasMask ? 'success' : 'danger'">
                {{ scope.row.hasMask ? '已标注' : '未标注' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="120">
            <template slot-scope="scope">
              <el-button
                size="mini"
                type="primary"
                @click="previewImage(scope.row)">
                预览
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <!-- 操作按钮区域 -->
      <div class="action-buttons" style="margin-top: 20px;">
        <el-button
          type="primary"
          :disabled="selectedImages.length === 0 || extracting"
          @click="startFeatureExtraction">
          <i class="el-icon-cpu" v-if="!extracting"></i>
          <i class="el-icon-loading" v-if="extracting"></i>
          {{ extracting ? '正在提取特征...' : '开始特征提取' }}
        </el-button>

        <el-button @click="refreshImageList">
          <i class="el-icon-refresh"></i>
          刷新列表
        </el-button>
      </div>

      <!-- 进度显示 -->
      <div v-if="extracting" class="progress-section" style="margin-top: 20px;">
        <el-progress
          :percentage="progress"
          :status="progress === 100 ? 'success' : null">
        </el-progress>
        <p style="margin-top: 10px;">{{ statusMessage }}</p>
      </div>

      <!-- 结果显示 -->
      <div v-if="extractionResult" class="result-section" style="margin-top: 20px;">
        <el-alert
          title="特征提取完成"
          type="success"
          :description="extractionResult.message"
          show-icon>
        </el-alert>

        <div style="margin-top: 10px;">
          <el-button type="success" @click="downloadResult">
            <i class="el-icon-download"></i>
            下载结果
          </el-button>

          <el-button type="primary" @click="startFeatureAnalysis">
            <i class="el-icon-data-analysis"></i>
            开始特征分析
          </el-button>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script>
import { getDatasets } from '@/api/dataset'
import {
  checkMaskExists,
  extractFeaturesFromAnnotated,
  getExtractionProgress,
  downloadExtractionResult
} from '@/api/feature'

export default {
  name: 'AnnotatedFeatureExtraction',
  data() {
    return {
      form: {
        datasetId: '',
        modality: 'US',
        extractionMethod: 0
      },
      datasets: [],
      imageList: [],
      selectedImages: [],
      extracting: false,
      progress: 0,
      statusMessage: '',
      extractionResult: null,
      taskId: null
    }
  },
  mounted() {
    this.loadDatasets()
  },
  methods: {
    async loadDatasets() {
      try {
        const response = await getDatasets()
        this.datasets = response.data || []
      } catch (error) {
        this.$message.error('加载数据集失败: ' + error.message)
      }
    },

    async onDatasetChange() {
      if (this.form.datasetId) {
        await this.loadImageList()
      } else {
        this.imageList = []
      }
    },

    async loadImageList() {
      try {
        // 这里需要实现获取数据集中所有图像的API
        // 暂时使用模拟数据
        const mockImages = await this.getMockImageList()

        // 检查每个图像是否有对应的mask
        for (let image of mockImages) {
          try {
            const hasMask = await checkMaskExists(image.imagePath, this.form.datasetId)
            image.hasMask = hasMask
          } catch (error) {
            image.hasMask = false
          }
        }

        this.imageList = mockImages.filter(img => img.hasMask) // 只显示已标注的图像
      } catch (error) {
        this.$message.error('加载图像列表失败: ' + error.message)
      }
    },

    async getMockImageList() {
      // 模拟数据，实际应该从API获取
      const mockData = []
      for (let category = 0; category < 2; category++) {
        for (let caseNum = 0; caseNum < 10; caseNum++) {
          mockData.push({
            imagePath: `${category}/${caseNum}/${this.form.modality}/image_0.png`,
            category: category,
            case: caseNum,
            hasMask: false // 将由checkMaskExists更新
          })
        }
      }
      return mockData
    },

    handleSelectionChange(selection) {
      this.selectedImages = selection
    },

    async startFeatureExtraction() {
      if (this.selectedImages.length === 0) {
        this.$message.warning('请选择要提取特征的图像')
        return
      }

      try {
        this.extracting = true
        this.progress = 0
        this.statusMessage = '正在提交特征提取任务...'

        const imagePaths = this.selectedImages.map(img => img.imagePath)

        const response = await extractFeaturesFromAnnotated({
          dataset_id: this.form.datasetId,
          image_paths: imagePaths,
          extraction_params: {
            mode: this.form.modality,
            method: this.form.extractionMethod,
            normalize: false,
            resample: { select: false, x: 0, y: 0, z: 0 }
          }
        })

        this.taskId = response.data.taskId
        this.statusMessage = '特征提取任务已提交，正在处理...'

        // 开始轮询进度
        this.pollProgress()

      } catch (error) {
        this.extracting = false
        this.$message.error('提交特征提取任务失败: ' + error.message)
      }
    },

    async pollProgress() {
      if (!this.taskId) return

      try {
        const response = await getExtractionProgress(this.taskId)
        const { progress, status, message } = response.data

        this.progress = progress
        this.statusMessage = message

        if (status === 'completed') {
          this.extracting = false
          this.extractionResult = {
            message: '特征提取完成，共处理了 ' + this.selectedImages.length + ' 张图像'
          }
          this.$message.success('特征提取完成！')
        } else if (status === 'failed') {
          this.extracting = false
          this.$message.error('特征提取失败: ' + message)
        } else {
          // 继续轮询
          setTimeout(() => this.pollProgress(), 2000)
        }
      } catch (error) {
        this.extracting = false
        this.$message.error('获取进度失败: ' + error.message)
      }
    },

    async downloadResult() {
      if (!this.taskId) return

      try {
        await downloadExtractionResult(this.taskId)
        this.$message.success('结果下载完成')
      } catch (error) {
        this.$message.error('下载失败: ' + error.message)
      }
    },

    startFeatureAnalysis() {
      // 跳转到特征分析页面，传递提取结果
      this.$router.push({
        path: '/feature/analysis',
        query: {
          taskId: this.taskId,
          datasetId: this.form.datasetId
        }
      })
    },

    previewImage(row) {
      // 实现图像预览功能
      this.$message.info('预览功能待实现')
    },

    refreshImageList() {
      if (this.form.datasetId) {
        this.loadImageList()
      }
    }
  }
}
</script>

<style scoped>
.annotated-feature-extraction {
  padding: 20px;
}

.box-card {
  max-width: 1200px;
  margin: 0 auto;
}

.image-list-section {
  margin-top: 20px;
  border-top: 1px solid #ebeef5;
  padding-top: 20px;
}

.action-buttons {
  text-align: center;
}

.progress-section, .result-section {
  border-top: 1px solid #ebeef5;
  padding-top: 20px;
}

.clearfix:before,
.clearfix:after {
  display: table;
  content: "";
}

.clearfix:after {
  clear: both;
}
</style>