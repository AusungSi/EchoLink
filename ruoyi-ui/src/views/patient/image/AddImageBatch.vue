<template>
  <div>
    <div>
      <el-steps :active="activeStep" simple>
        <el-step title="文件选择" icon="el-icon-folder-opened">
        </el-step>
        <el-step title="数据配置" icon="el-icon-edit">
        </el-step>
        <el-step title="上传状态" icon="el-icon-upload"></el-step>
      </el-steps>
      
      <!-- 步骤1: 文件夹选择 -->
      <div v-show="activeStep === 0" style="margin-top: 20px">
        <el-form label-width="100px" label-position="left">
          <el-form-item label="选择文件夹">
            <div>
              <input 
                type="file" 
                ref="folderInput" 
                webkitdirectory 
                directory 
                multiple 
                @change="handleFolderSelect"
                style="display: none"
              />
              <el-button 
                type="primary" 
                icon="el-icon-folder-opened"
                @click="$refs.folderInput.click()"
              >
                上传文件夹
              </el-button>
              <div v-if="selectedFolder" style="margin-top: 10px">
                <el-tag type="success">已选择文件夹: {{ selectedFolder.name }}</el-tag>
                <span style="margin-left: 10px">文件数量: {{ selectedFiles.length }}</span>
              </div>
            </div>
          </el-form-item>
        </el-form>
        
        <div style="text-align: center; margin-top: 20px">
          <el-button 
            type="primary" 
            @click="analyzeSelectedFiles"
            :disabled="!selectedFolder"
          >
            解析内容
          </el-button>
        </div>
      </div>
      
      <!-- 步骤2: 数据集选择和配置 -->
      <div v-show="activeStep === 1" style="margin-top: 20px">
        <el-form label-width="100px" label-position="left">
          <el-form-item label="数据集">
            <DataSetSelector :selectDataSet="selectDataSet" @change="datasetChange"/>
          </el-form-item>
        </el-form>
        
        <div style="text-align: center; margin-top: 20px">
          <el-button @click="activeStep = 0">上一步</el-button>
          <el-button 
            type="primary" 
            @click="activeStep = 2"
            :disabled="!selectDataSet.id"
          >
            下一步
          </el-button>
        </div>
      </div>
      
      <!-- 步骤3: 数据选择和上传 -->
      <div v-show="activeStep === 2" style="margin-top: 10px">
        <el-form ref="mainForm" v-loading="loading" :model="{}"
                 :element-loading-text="loadingText"
                 size="mini" label-width="80px" label-position="left" :rules="rules">
          <el-form-item label="数据选择">
          </el-form-item>
          <el-table ref="multipleTable" height="50vh" :data="groupFiles" :default-sort="{prop: 'group'}">
            <el-table-column
              type="selection"
              width="55"
            >
            </el-table-column>
            <el-table-column sortable label="索引" prop="group"/>
            <el-table-column sortable label="本地大小">
              <template slot-scope="scope">
                {{ scope.row.size.toFixed(2) }} MB
              </template>
            </el-table-column>
            <el-table-column sortable label="远程大小">
              <template slot-scope="scope">
                {{ getGroupRemoteSize(scope.row).toFixed(2) }} MB
              </template>
            </el-table-column>
            <el-table-column label="上传状态"
                             :filters="[{ text: '已上传', value: true }, { text: '未上传', value: false }]"
                             :filter-method="filterUpload"
                             filter-placement="bottom-end"
            >
              <template slot-scope="scope">
                <el-tag
                  v-if="checkUploadStatus(scope.row)"
                  type="success">
                  已上传
                </el-tag>
                <el-tag type="warning" v-else-if="getGroupRemoteSize(scope.row) > 0">
                  部分上传
                  <span style="font-size: 10px; color: #999;">(远程:{{getGroupRemoteSize(scope.row).toFixed(2)}}MB 本地:{{scope.row.size.toFixed(2)}}MB)</span>
                </el-tag>
                <el-tag type="danger" v-else>
                  未上传
                  <span style="font-size: 10px; color: #999;">(远程:{{getGroupRemoteSize(scope.row).toFixed(2)}}MB 本地:{{scope.row.size.toFixed(2)}}MB)</span>
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
          <el-row style="margin-top: 10px" :gutter="12" type="flex" justify="center">
            <el-col :span="3">
              <el-button @click="activeStep=1">上一步</el-button>
            </el-col>
            <el-col :span="1"/>
            <el-col :span="3">
              <el-button type="primary" @click="handleUploadClick">开始上传</el-button>
            </el-col>
          </el-row>
        </el-form>
        <el-row type="flex" v-if="loading" style="margin-top: 10px" :gutter="24" :justify="'center'">
          <el-col :span="1"></el-col>
          <el-col :span="20">
            <el-progress v-if="true" :text-inside="true" :stroke-width="20" :percentage="uploadProgress"></el-progress>
          </el-col>
          <el-col :span="2">
            <el-tooltip class="item" effect="dark" content="终止" placement="top-start">
              <el-button @click="stop=true" size="mini" type="danger" icon="el-icon-close" circle></el-button>
            </el-tooltip>
          </el-col>
        </el-row>

      </div>

    </div>

  </div>


</template>
<script>
import {
  getDatasetFileInfo,
  getReIndexes,
  getReIndexesState,
  uploadFileBatch
} from "@/api/dataSet/fileManage";
import DataSetSelector from "@/components/DataSet/DataSetSelector.vue";
import {getOrDefault, isNotNull} from "@/api/tool/data";

export default {
  name: "AddImageBatch",
  components: {DataSetSelector},
  data() {
    return {
      showNotice:false,
      selectedFolder: null,
      selectedFiles: [],
      selectDataSet: {},
      groupFiles: [],
      activeStep: 0,
      pageSize: 10,
      pageNum: 0,
      datasetLit: [],
      datasetPathInfo: {},
      showUnUpload: false,
      maxUploadSize: 10*1024*1024, // 增加到10MB
      loading: false,
      totalSize: 0,
      uploadProgress: 0,
      stop: false,
      loadingText: "上传中，请保持页面打开",
      rules: {
        dataset: [
          {
            validator: (rule, value, callback) => {
              if (!isNotNull(this.selectDataSet.id)||this.selectDataSet.id==='') {
                callback(new Error("请选择数据集"));
              } else {
                callback();
              }
            }, trigger: 'blur'
          }
        ],
      }
    }
  },
  mounted() {
    console.log('=== 🎯 AddImageBatch.vue 组件已加载 [VERSION 2.0] ===');
    console.log('当前时间:', new Date().toLocaleString());
  },
  methods: {
    getOrDefault,
    
    // 处理上传按钮点击
    handleUploadClick() {
      console.log('🖱️ [BUTTON CLICK] 开始上传按钮被点击!');
      console.log('当前时间:', new Date().toLocaleString());
      this.uploadBatch();
    },
    
    // 获取组的远程总大小（只计算image.png文件）
    getGroupRemoteSize(row) {
      if (!this.datasetPathInfo || typeof this.datasetPathInfo !== 'object' || !row.files) {
        return 0;
      }
      
      let totalRemoteSize = 0;
      row.files.forEach((fileInfo, index) => {
        const fileName = fileInfo.name.toLowerCase();
        // 只计算 image.png 文件的远程大小
        if (fileName === 'image.png') {
          const serverFileName = this.getServerFileName(fileInfo, index, row.group);
          const remoteFileSize = getOrDefault(this.datasetPathInfo[serverFileName], 0);
          // 服务器返回的已经是MB单位，直接使用
          const remoteSizeInMB = typeof remoteFileSize === 'number' ? remoteFileSize : 0;
          totalRemoteSize += remoteSizeInMB;
        }
      });
      
      return totalRemoteSize;
    },
    
    // 根据本地文件生成服务器文件名
    getServerFileName(fileInfo, index, groupName = null) {
      const fileName = fileInfo.name.toLowerCase();
      
      // 只处理 image.png 文件，忽略 mask.png 文件
      if (fileName === 'image.png') {
        // 找到当前文件在整个组中的索引位置
        const currentGroup = this.groupFiles.find(g => g.group === groupName);
        if (currentGroup) {
          // 只计算 image.png 文件的索引
          const imageFiles = currentGroup.files.filter(f => f.name.toLowerCase() === 'image.png');
          const fileIndexInImages = imageFiles.findIndex(f => f === fileInfo);
          
          if (fileIndexInImages !== -1) {
            // 根据文件扩展名生成服务器文件名
            const extension = fileName.substring(fileName.lastIndexOf('.'));
            return `image_${fileIndexInImages}${extension}`;
          }
        }
      }
      
      // 对于非 image.png 文件（如 mask.png），返回一个不存在的文件名
      // 这样 checkUploadStatus 会正确处理这些文件
      return `non_image_file_${fileInfo.name}`;
    },
    
    // 检查上传状态的调试方法
    checkUploadStatus(row) {
      // 确保datasetPathInfo是一个有效的对象
      if (!this.datasetPathInfo || typeof this.datasetPathInfo !== 'object') {
        return false;
      }
      
      // 计算该组的总远程大小
      let totalRemoteSize = 0;
      let hasAnyRemoteFiles = false;
      
      if (row.files && row.files.length > 0) {
        // 遍历组内所有文件，累加远程大小
        row.files.forEach((fileInfo, index) => {
          const serverFileName = this.getServerFileName(fileInfo, index);
          const remoteFileSize = getOrDefault(this.datasetPathInfo[serverFileName], 0);
          // 服务器返回的已经是MB单位，直接使用
          const remoteSizeInMB = typeof remoteFileSize === 'number' ? remoteFileSize : 0;
          totalRemoteSize += remoteSizeInMB;
          
          // 检查是否有任何文件在远程存在（大小大于0）
          if (remoteSizeInMB > 0) {
            hasAnyRemoteFiles = true;
          }
        });
      }
      
      const localSize = row.size;
      const remoteSizeFixed = totalRemoteSize.toFixed(2);
      const localSizeFixed = localSize.toFixed(2);
      
      // 计算大小差异和匹配策略
      const sizeDifference = Math.abs(totalRemoteSize - localSize);
      const sizeTolerancePercent = 0.05; // 5%的容错率
      const sizeTolerance = localSize * sizeTolerancePercent;
      const isWithinTolerance = sizeDifference <= sizeTolerance;
      
      // 检查是否所有文件都已上传（只检查 image.png 文件）
      let allFilesUploaded = true;
      if (row.files && row.files.length > 0) {
        row.files.forEach((fileInfo, index) => {
          const fileName = fileInfo.name.toLowerCase();
          
          // 只检查 image.png 文件的上传状态，忽略 mask.png 文件
          if (fileName === 'image.png') {
            const serverFileName = this.getServerFileName(fileInfo, index, row.group);
            const remoteFileSize = getOrDefault(this.datasetPathInfo[serverFileName], 0);
            const localFileSize = fileInfo.size / (1024 * 1024); // 转换为MB
            
            // 检查 image.png 文件是否已上传
            const fileExists = this.datasetPathInfo.hasOwnProperty(serverFileName);
            if (!fileExists || remoteFileSize === 0) {
              allFilesUploaded = false;
            }
          }
          // mask.png 文件直接忽略，不影响上传状态
        });
      }
      
      // 只在调试模式且有问题时输出日志
      if (process.env.NODE_ENV === 'development' && row.group === '0' && !allFilesUploaded) {
        console.log(`🔍 检查上传状态 - 组: ${row.group} [有未上传文件]`);
        console.log(`  远程总大小: ${remoteSizeFixed}MB, 本地大小: ${localSizeFixed}MB`);
        console.log(`  所有文件已上传: ${allFilesUploaded ? '✓' : '✗'}`);
        console.log(`  服务器文件总数:`, Object.keys(this.datasetPathInfo).length);
        console.log(`  服务器文件列表:`, Object.keys(this.datasetPathInfo));
        
        // 显示前5个文件的详细映射
        if (row.files && row.files.length > 0) {
          console.log(`  文件映射详情 (前5个):`);
          row.files.slice(0, 5).forEach((fileInfo, index) => {
            const fileName = fileInfo.name.toLowerCase();
            const serverFileName = this.getServerFileName(fileInfo, index, row.group);
            const localFileSize = fileInfo.size / (1024 * 1024);
            
            if (fileName === 'image.png') {
              const remoteFileSize = getOrDefault(this.datasetPathInfo[serverFileName], 0);
              const exists = this.datasetPathInfo.hasOwnProperty(serverFileName);
              const status = exists && remoteFileSize > 0 ? '✅' : '❌';
              console.log(`    ${fileInfo.name} -> ${serverFileName}: 本地${localFileSize.toFixed(2)}MB 远程${remoteFileSize?.toFixed(2)}MB (存在: ${exists}) ${status}`);
            } else {
              console.log(`    ${fileInfo.name} -> [忽略]: 本地${localFileSize.toFixed(2)}MB (mask文件不检查上传状态)`);
            }
          });
        }
        
        // 只显示前5个未上传的 image.png 文件
        if (row.files && row.files.length > 0) {
          const unuploadedFiles = [];
          row.files.forEach((fileInfo, index) => {
            const fileName = fileInfo.name.toLowerCase();
            
            // 只检查 image.png 文件
            if (fileName === 'image.png') {
              const serverFileName = this.getServerFileName(fileInfo, index, row.group);
              const remoteFileSize = getOrDefault(this.datasetPathInfo[serverFileName], 0);
              const exists = this.datasetPathInfo.hasOwnProperty(serverFileName);
              
              if (!exists || remoteFileSize === 0) {
                unuploadedFiles.push({
                  local: fileInfo.name,
                  server: serverFileName,
                  reason: !exists ? '文件不存在' : '文件大小为0'
                });
              }
            }
            // mask.png 文件不检查
          });
          
          if (unuploadedFiles.length > 0) {
            console.log(`  未上传的image.png文件 (前5个):`, unuploadedFiles.slice(0, 5));
          }
        }
      }
      
      // 新的判断逻辑：所有文件都已上传
      return allFilesUploaded;
    },
    
    // 处理文件夹选择
    handleFolderSelect(event) {
      const files = Array.from(event.target.files);
      if (files.length > 0) {
        // 从第一个文件的路径获取文件夹信息
        const firstFile = files[0];
        const pathParts = firstFile.webkitRelativePath.split('/');
        
        this.selectedFolder = {
          name: pathParts[0], // 顶级文件夹名称
          path: firstFile.webkitRelativePath.substring(0, firstFile.webkitRelativePath.indexOf('/'))
        };
        
        this.selectedFiles = files.map(file => ({
          file: file,
          name: file.name,
          size: file.size,
          relativePath: file.webkitRelativePath,
          type: file.type
        }));
        
        console.log('Selected folder:', this.selectedFolder);
        console.log('Selected files:', this.selectedFiles);
      }
    },
    
    // 解析选中的文件
    analyzeSelectedFiles() {
      if (!this.selectedFiles.length) {
        this.$message.warning('请先选择文件夹');
        return;
      }
      
      console.log('🔍 开始解析文件, 总数:', this.selectedFiles.length);
      
      // 定义允许的文件类型
      const allowedExtensions = ['.jpg', '.jpeg', '.png', '.bmp'];
      
      // 统计跳过的文件类型
      const skippedTypes = {};
      
      // 过滤掉不支持的文件类型
      const validFiles = this.selectedFiles.filter(fileInfo => {
        const extension = fileInfo.name.toLowerCase().substring(fileInfo.name.lastIndexOf('.'));
        const isValidType = allowedExtensions.includes(extension);
        
        if (!isValidType) {
          // 统计跳过的文件类型，而不是每个文件都输出警告
          skippedTypes[extension] = (skippedTypes[extension] || 0) + 1;
        }
        
        return isValidType;
      });
      
      // 汇总显示跳过的文件类型统计
      if (Object.keys(skippedTypes).length > 0) {
        console.log('⚠️ 跳过的文件类型统计:');
        Object.entries(skippedTypes).forEach(([type, count]) => {
          console.log(`   ${type}: ${count} 个文件`);
        });
      }
      
      console.log(`📊 有效图像文件数: ${validFiles.length}/${this.selectedFiles.length}`);
      
      this.groupFiles = [];
      this.totalSize = 0;
      
      // 按文件夹路径分组文件
      const fileGroups = {};
      
      validFiles.forEach((fileInfo, index) => {
        const pathParts = fileInfo.relativePath.split('/');
        if (index < 20) { // 只打印前20个有效文件
          console.log(`📁 文件 ${index + 1}: ${fileInfo.name}, 路径: ${fileInfo.relativePath}`);
        }
        
        // 使用文件夹路径作为组名，根据实际路径结构调整
        let groupName;
        if (pathParts.length >= 3) {
          // 对于路径 Liver_HCC_ICC/1/99/US/image.png，使用案例编号 "99" 作为组名
          groupName = pathParts[2]; // 案例编号，例如 "99", "98", "97"
        } else if (pathParts.length >= 2) {
          // 如果只有2级，使用第二级作为组名
          groupName = pathParts[1];
        } else {
          // 如果是根目录文件，使用文件名作为组名
          groupName = fileInfo.name;
        }
        
        if (!fileGroups[groupName]) {
          fileGroups[groupName] = {
            group: groupName,
            files: [],
            size: 0
          };
        }
        
        fileGroups[groupName].files.push(fileInfo);
        fileGroups[groupName].size += fileInfo.size;
        this.totalSize += fileInfo.size;
      });
      
      // 转换为数组格式（只计算image.png文件的大小）
      this.groupFiles = Object.values(fileGroups).map(group => ({
        group: group.group,
        files: group.files,
        size: group.files.filter(f => f.name.toLowerCase() === 'image.png')
                          .reduce((sum, f) => sum + f.size, 0) / (1024 * 1024) // 只计算image.png文件大小，转换为MB
      }));
      
      console.log('🗂️ 分组完成，组数:', this.groupFiles.length);
      console.log('📋 组名示例 (前5个):', this.groupFiles.slice(0, 5).map(g => g.group));
      
      if (this.groupFiles.length === 0) {
        this.$message.error('没有找到支持的图像文件，请检查文件夹内容');
        return;
      }
      
      // 进入下一步
      this.activeStep = 1;
    },
    
    // 数据集选择改变事件
    datasetChange(value) {
      console.log('🔄 数据集选择发生变化:', value);
      console.log('📋 当前数据集对象:', this.selectDataSet);
      console.log('🔗 datasetChange 方法被调用，时间:', new Date().toLocaleTimeString());
      
      if (!this.selectDataSet.id || this.selectDataSet.id === "") {
        console.log('⚠️ 数据集ID为空，重置datasetPathInfo');
        this.datasetPathInfo = {}
        return
      }
      
      // 统一使用十六进制转换方式调用API
      const hexPath = BigInt(this.selectDataSet.id).toString(16).toUpperCase();
      console.log('🔢 数据集ID:', this.selectDataSet.id);
      console.log('🔤 转换后的十六进制路径:', hexPath);
      
      // 调用API获取数据集文件信息
      console.log('📡 即将调用getDatasetFileInfo API...');
      getDatasetFileInfo({path: hexPath}).then(response => {
        console.log('📨 getDatasetFileInfo API响应:', response);
        console.log('📨 响应状态码:', response?.code);
        console.log('📨 响应数据类型:', typeof response?.data);
        console.log('📨 响应数据内容:', response?.data);
        
        if (response.code === 200 && response.data) {
          this.datasetPathInfo = response.data;
          console.log('✅ 数据集文件信息获取成功，包含', Object.keys(this.datasetPathInfo).length, '个文件信息');
          
          // 显示前10个文件示例
          const fileNames = Object.keys(this.datasetPathInfo);
          if (fileNames.length > 0) {
            console.log('📁 文件示例 (前10个):', fileNames.slice(0, 10));
            console.log('📊 文件大小示例:', fileNames.slice(0, 5).map(name => 
              `${name}: ${this.datasetPathInfo[name]?.toFixed(2)}MB`
            ));
          } else {
            console.log('🔍 数据集文件信息为空对象');
          }
        } else {
          console.warn('⚠️ API调用成功但返回空数据或失败状态:', response);
          console.warn('   响应码:', response?.code);
          console.warn('   响应消息:', response?.msg);
          this.datasetPathInfo = {}; // 设置为空对象
          if (response.msg) {
            this.$message.warning('获取数据集信息失败: ' + response.msg);
          }
        }
      }).catch(error => {
        console.error('❌ getDatasetFileInfo API调用异常:', error);
        console.error('   错误类型:', error.constructor.name);
        console.error('   错误消息:', error.message);
        this.datasetPathInfo = {}; // 设置为空对象，允许继续操作
        this.$message.warning('无法获取数据集文件信息，将使用默认设置进行上传');
      })
    },
    
    // 开始批量上传
    async uploadBatch() {
      console.log('=== 🚀 开始上传流程 [VERSION 2.0] ===');
      
      // 验证表单
      let valida = true
      this.$refs.mainForm.validate((_valida) => {
        valida = _valida
      })
      if (!valida) return
      if (this.selectDataSet.id === "" || !isNotNull(this.selectDataSet.id)) {
        this.$message.warning('请选择数据集');
        return;
      }
      
      let selectData = this.$refs.multipleTable.selection
      console.log('=== 📋 选中的数据组详情 ===', selectData);
      if (selectData.length === 0) {
        this.$message.warning('请选择要上传的文件');
        return;
      }

      window.onbeforeunload = function (e) {
        e.preventDefault()
        window.onbeforeunload = null
      }
      
      let form = new FormData()
      let curSize = 0
      let uploadSize = 0
      this.uploadProgress = 0
      this.stop = false
      this.loading = true
      this.loadingText = "上传中，请保持页面打开"
      this.totalSize = 0
      
      // 计算总大小（只计算image.png文件）
      for (let i = 0; i < selectData.length; i++) {
        for (let j = 0; j < selectData[i].files.length; j++) {
          const fileInfo = selectData[i].files[j];
          const fileName = fileInfo.name.toLowerCase();
          if (fileName === 'image.png') {
            this.totalSize += fileInfo.size
          }
        }
      }
      
      // 开始上传
      console.log('=== 🔄 开始文件上传循环 ===');
      const totalImageFiles = selectData.reduce((sum, group) => 
        sum + group.files.filter(f => f.name.toLowerCase() === 'image.png').length, 0
      );
      console.log('总组数:', selectData.length, '总文件数:', selectData.reduce((sum, group) => sum + group.files.length, 0), '实际上传文件数(image.png):', totalImageFiles);
      for (let i = 0; i < selectData.length; i++) {
        console.log(`=== 📁 处理第 ${i+1}/${selectData.length} 组: "${selectData[i].group}" ===`);
        console.log(`   文件数量: ${selectData[i].files.length}`);
        for (let j = 0; j < selectData[i].files.length; j++) {
          if (this.stop) {
            console.log('=== ⏹️ 用户终止上传 ===');
            this.loading = false
            this.uploadProgress = 0
            this.refreshDatasetInfo()
            this.reIndexes()
            return
          }
          
          const fileInfo = selectData[i].files[j]
          
          // 只上传 image.png 文件，跳过 mask.png 文件
          const fileName = fileInfo.name.toLowerCase();
          if (fileName !== 'image.png') {
            console.log(`   ⏭️ 跳过文件: ${fileInfo.name} (只上传image.png文件)`);
            continue; // 跳过非image.png文件
          }
          
          // 从原始路径重构5级目录结构：class/case/mode/filename
          // 原始路径示例：Liver_HCC_ICC/1/99/US/image.png
          const pathParts = fileInfo.relativePath.split('/')
          let uploadPath = fileInfo.name // 默认使用文件名
          
          if (pathParts.length >= 5) {
            // 标准5级结构：数据集/类别/案例/模态/文件
            const classDir = pathParts[1]    // "1"
            const caseDir = pathParts[2]     // "99"  
            const modeDir = pathParts[3]     // "US"
            const fileName = pathParts[4]    // "image.png"
            uploadPath = `${classDir}/${caseDir}/${modeDir}/${fileName}`
          } else {
            // 兜底：使用组名作为类别
            const group = selectData[i].group.replaceAll("/","_")
            uploadPath = `${group}/${fileInfo.name}`
          }
          
          console.log(`   📄 处理文件 ${j+1}/${selectData[i].files.length}: ${fileInfo.name}`);
          console.log(`      文件大小: ${(fileInfo.size/(1024*1024)).toFixed(2)}MB`);
          console.log(`      当前批次大小: ${(curSize/(1024*1024)).toFixed(2)}MB`);
          console.log(`      添加后大小: ${((curSize + fileInfo.size)/(1024*1024)).toFixed(2)}MB`);
          console.log(`      大小限制: ${(this.maxUploadSize/(1024*1024)).toFixed(2)}MB`);
          
          // 检查是否需要发送当前批次
          if (curSize + fileInfo.size > this.maxUploadSize && form.getAll('file').length > 0) {
            // 发送当前批次
            console.log('=== 📤 触发批次上传 ===');
            console.log('   当前批次文件数:', form.getAll('file').length);
            console.log('   批次总大小:', (curSize/(1024*1024)).toFixed(2) + 'MB');
            try {
              let response = await uploadFileBatch({"datasetId": this.selectDataSet.id}, form)
              console.log('   批次上传响应:', response);
              
              if (response.code !== 200) {
                console.error('=== ❌ 批次上传失败 ===');
                this.loading = false
                this.uploadProgress = 0
                this.refreshDatasetInfo()
                this.$message.error(response.msg || '上传失败');
                return
              } else {
                console.log('   ✅ 批次上传成功');
              }
            } catch (e) {
              console.error('=== ❌ 批次上传异常 ===', e);
              this.loading = false
              this.uploadProgress = 0
              this.refreshDatasetInfo()
              this.reIndexes()
              this.$message.error('上传失败：' + e.message);
              return
            }
            
            uploadSize += curSize
            this.uploadProgress = Math.round((uploadSize / this.totalSize) * 100)
            console.log('   📊 当前进度:', this.uploadProgress + '%');
            curSize = 0
            form = new FormData()
          }
          
          // 添加当前文件到批次
          console.log(`   ➕ 添加文件到批次: ${uploadPath}`);
          form.append("file",
            fileInfo.file,
            uploadPath
          )
          curSize += fileInfo.size
          console.log(`   📦 批次文件数: ${form.getAll('file').length}, 批次大小: ${(curSize/(1024*1024)).toFixed(2)}MB`);
        }
      }
      
      // 上传剩余文件
      if (curSize !== 0) {
        console.log('=== 📤 上传最后一批文件 ===');
        console.log('   文件数量:', form.getAll('file').length);
        console.log('   批次大小:', (curSize/(1024*1024)).toFixed(2) + 'MB');
        try {
          let response = await uploadFileBatch({"datasetId": this.selectDataSet.id}, form)
          console.log('   最后一批上传响应:', response);
          
          if (response.code !== 200) {
            console.error('=== ❌ 最后一批上传失败 ===');
            this.$message.error(response.msg || '上传失败');
          } else {
            console.log('   ✅ 最后一批上传成功');
          }
        } catch (e) {
          console.error('=== ❌ 最后一批上传异常 ===', e);
          this.$message.error('最后一批上传失败：' + e.message);
        }
        this.uploadProgress = 100
      }
      
      this.loading = false
      window.onbeforeunload = null
      
      if (!this.stop) {
        console.log('=== 🎉 上传流程完成 ===');
        this.$message.success('上传完成');
      }
      
      console.log('=== ⏱️ 等待2秒让服务器处理文件... ===');
      // 等待2秒让服务器有时间处理文件
      setTimeout(() => {
        console.log('=== 🔄 开始刷新数据集信息 ===');
        this.refreshDatasetInfo()
        this.reIndexes()
      }, 2000)
    },
    
    // 刷新数据集信息
    refreshDatasetInfo() {
      console.log('开始刷新数据集文件信息...');
      if (!this.selectDataSet.id || this.selectDataSet.id === "") {
        console.log('数据集ID为空，跳过刷新');
        return;
      }
      
      const hexPath = BigInt(this.selectDataSet.id).toString(16).toUpperCase();
      console.log('刷新使用的十六进制路径:', hexPath);
      
      getDatasetFileInfo({path: hexPath}).then(response => {
        if (response.code === 200 && response.data) {
          this.datasetPathInfo = response.data;
          console.log('数据集信息已刷新，包含', Object.keys(this.datasetPathInfo).length, '个文件信息');
        } else {
          console.warn('刷新时API调用成功但返回空数据或失败状态:', response);
          this.datasetPathInfo = {};
        }
      }).catch(error => {
        console.error('刷新数据集文件信息失败:', error);
        this.datasetPathInfo = {};
      })
    },

    // 重新索引
    reIndexes() {
      this.loading = true
      this.loadingText = "正在编制索引"
      
      getReIndexes({"datasetId": this.selectDataSet.id}).then(response => {
        if (response.code === 200) {
          let interval = setInterval(() => {
            getReIndexesState({"taskId": response.data}).then(response => {
              if (response.code === 200) {
                this.uploadProgress = response.data
                if (response.data >= 100) {
                  this.loading = false
                  clearInterval(interval)
                }
              }
            })
          }, 1000)
        }
      })
    },
    
    // 过滤上传状态
    filterUpload(value, row) {
      return this.checkUploadStatus(row) === value;
    }
  }
}
</script>
<style scoped lang="scss">

</style>
