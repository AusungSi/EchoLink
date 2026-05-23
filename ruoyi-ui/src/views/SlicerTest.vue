<template>
  <div class="slicer-test-page">
    <el-card class="box-card">
      <div slot="header" class="clearfix">
        <span>Vue-Slicer集成测试页面</span>
      </div>
      
      <!-- 连接状态 -->
      <el-row :gutter="20" style="margin-bottom: 20px;">
        <el-col :span="12">
          <el-tag :type="$slicerConnected.value ? 'success' : 'danger'" size="medium">
            {{ $slicerConnected.value ? '已连接' : '未连接' }}
          </el-tag>
        </el-col>
        <el-col :span="12">
          <el-button @click="refreshStatus" size="small">刷新状态</el-button>
        </el-col>
      </el-row>
      
      <!-- 环境信息 -->
      <el-collapse v-model="activeNames" accordion>
        <el-collapse-item title="环境检测信息" name="env">
          <div class="env-info">
            <p><strong>运行模式:</strong> 
              <el-tag :type="envInfo.isEmbedded ? 'success' : 'warning'">
                {{ envInfo.isEmbedded ? '内嵌模式' : '外部模式' }}
              </el-tag>
              <el-button @click="toggleForceEmbedded" size="mini" style="margin-left: 10px;">
                {{ forceEmbedded !== null ? '取消强制' : '强制内嵌模式' }}
              </el-button>
            </p>
            <p v-if="forceEmbedded !== null">
              <strong>强制设置:</strong> 
              <el-tag type="info">强制{{ forceEmbedded ? '内嵌' : '外部' }}模式</el-tag>
            </p>
            <p><strong>API端口:</strong> {{ envInfo.apiPort || '未设置' }}</p>
            <p><strong>桥接服务:</strong> {{ envInfo.useBridgeService ? '是' : '否' }}</p>
            <p><strong>User Agent:</strong> {{ envInfo.userAgent }}</p>
            <p><strong>协议:</strong> {{ envInfo.protocol }}</p>
            <p><strong>Qt对象:</strong> {{ envInfo.hasQtObject ? '存在' : '不存在' }}</p>
            <p><strong>框架嵌入:</strong> {{ envInfo.isFramed ? '是' : '否' }}</p>
            <p><strong>页面标题:</strong> {{ envInfo.title }}</p>
          </div>
        </el-collapse-item>
      </el-collapse>
      
      <!-- 标注测试 -->
      <div style="margin-top: 20px;">
        <h3>标注功能测试</h3>
        <el-form ref="form" :model="form" label-width="120px">
          <el-form-item label="数据集ID">
            <el-input v-model="form.datasetId" placeholder="请输入数据集ID"></el-input>
          </el-form-item>
          <el-form-item label="案例ID">
            <el-input v-model="form.caseId" placeholder="请输入案例ID"></el-input>
          </el-form-item>
          <el-form-item label="图像路径">
            <el-input 
              v-model="form.imagePath" 
              placeholder="可选：请输入超声图像文件路径"
              type="textarea"
              :rows="2">
            </el-input>
            <div class="form-help-text">
              示例: C:\\medical_data\\ultrasound\\case001.nii.gz 或留空使用示例数据
            </div>
          </el-form-item>
          <el-form-item label="工作流类型">
            <el-select v-model="form.workflowType" placeholder="选择工作流类型">
              <el-option label="超声图像标注" value="ultrasound"></el-option>
              <el-option label="一般标注" value="general"></el-option>
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button 
              type="primary" 
              @click="testAnnotation" 
              :loading="loading"
              :disabled="!$slicerConnected.value || !form.datasetId || !form.caseId">
              {{ loading ? '启动中...' : '开始标注' }}
            </el-button>
            <el-button @click="resetForm">重置</el-button>
          </el-form-item>
        </el-form>
      </div>

      <!-- 操作日志 -->
      <div style="margin-top: 20px;">
        <h3>操作日志</h3>
        <div class="log-container">
          <div
            v-for="(log, index) in logs"
            :key="index"
            :class="['log-entry', log.type]">
            [{{ log.time }}] {{ log.message }}
          </div>
        </div>
        <el-button @click="clearLogs" size="small" type="text">清除日志</el-button>
      </div>
    </el-card>
  </div>
</template>

<script>
export default {
  name: 'SlicerTestPage',
  data() {
    return {
      activeNames: [],
      envInfo: {},
      forceEmbedded: null,
      form: {
        datasetId: 'ultrasound_dataset_001',
        caseId: 'patient_case_001',
        imagePath: '',
        workflowType: 'ultrasound'
      },
      loading: false,
      logs: []
    }
  },
  
  created() {
    this.refreshEnvironmentInfo();
    this.addLog('页面加载完成', 'info');
    
    // 监听连接状态变化
    this.$slicer.on('onConnected', () => {
      this.addLog('Slicer连接成功', 'success');
      this.refreshEnvironmentInfo();
    });
    
    this.$slicer.on('onDisconnected', () => {
      this.addLog('Slicer连接断开', 'error');
    });
  },
  
  methods: {
    refreshEnvironmentInfo() {
      this.envInfo = this.$getSlicerEnvironmentInfo();
    },
    
    refreshStatus() {
      this.refreshEnvironmentInfo();
      this.addLog('状态已刷新', 'info');
    },
    
    toggleForceEmbedded() {
      if (this.forceEmbedded === null) {
        // 强制设置为内嵌模式
        this.forceEmbedded = true;
        window.FORCE_EMBEDDED_MODE = true;
        this.addLog('强制设置为内嵌模式', 'info');
      } else {
        // 取消强制设置
        this.forceEmbedded = null;
        delete window.FORCE_EMBEDDED_MODE;
        this.addLog('取消强制设置，使用自动检测', 'info');
      }
      
      // 刷新环境信息
      this.refreshEnvironmentInfo();
      this.$message.success(this.forceEmbedded ? '已强制设置为内嵌模式' : '已取消强制设置');
    },
    
    async testAnnotation() {
      this.loading = true;
      
      try {
        this.addLog(`发起标注请求: ${this.form.datasetId}/${this.form.caseId}`, 'info');
        
        // 使用增强的标注功能
        const options = {
          imagePath: this.form.imagePath || null,
          workflowType: this.form.workflowType
        };
        
        const result = await this.$startAnnotation(this.form.datasetId, this.form.caseId, options);
        
        this.addLog(`标注请求成功: ${result.message}`, 'success');
        this.addLog(`运行模式: ${result.mode || '未知'}`, 'info');
        this.addLog(`桥接类型: ${result.bridge || '未知'}`, 'info');
        this.addLog(`工作流类型: ${result.workflow || this.form.workflowType}`, 'info');
        if (result.image_path) {
          this.addLog(`图像路径: ${result.image_path}`, 'info');
        }
        
        this.$message.success(result.message || '标注请求发送成功');
        
      } catch (error) {
        this.addLog(`标注请求失败: ${error.message}`, 'error');
        this.$message.error(`标注启动失败: ${error.message}`);
        console.error('标注测试失败:', error);
      } finally {
        this.loading = false;
      }
    },
    
    resetForm() {
      this.form = {
        datasetId: 'ultrasound_dataset_001',
        caseId: 'patient_case_001',
        imagePath: '',
        workflowType: 'ultrasound'
      };
    },
    
    addLog(message, type = 'info') {
      const time = new Date().toLocaleTimeString();
      this.logs.unshift({ message, type, time });
      
      // 限制日志数量
      if (this.logs.length > 50) {
        this.logs = this.logs.slice(0, 50);
      }
    },
    
    clearLogs() {
      this.logs = [];
      this.addLog('日志已清空', 'info');
    }
  }
}
</script>

<style scoped>
.slicer-test-page {
  padding: 20px;
  max-width: 800px;
  margin: 0 auto;
}

.env-info p {
  margin: 8px 0;
}

.log-container {
  max-height: 300px;
  overflow-y: auto;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  padding: 10px;
  background: #fafafa;
}

.log-entry {
  margin: 4px 0;
  padding: 4px 8px;
  border-radius: 3px;
  font-family: 'Courier New', monospace;
  font-size: 12px;
}

.log-entry.success {
  background: #f0f9ff;
  color: #067f23;
  border-left: 3px solid #67c23a;
}

.log-entry.error {
  background: #fef0f0;
  color: #f56565;
  border-left: 3px solid #f56c6c;
}

.log-entry.info {
  background: #f4f4f5;
  color: #606266;
  border-left: 3px solid #909399;
}

.form-help-text {
  font-size: 12px;
  color: #909399;
  margin-top: 5px;
  line-height: 1.4;
}
</style>