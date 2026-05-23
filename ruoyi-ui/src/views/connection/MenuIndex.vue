<template>
  <el-container style="height: 100%;position: relative;padding: 0">
    <el-aside :style="{width:sideWidth+10+'px'}"
              style="height: 100%;padding: 0;margin: 0;align-items: center;display: flex">
      <el-menu :style="{width:sideWidth+'px'}" style="height: 100%;padding:0;margin: 0" :default-active="activeIndex"
               class="el-menu-vertical-demo" :collapse="collapse" @select="handleSelect">
        <el-menu-item index="1">
          <i class="el-icon-menu"></i>
          <span slot="title">数据预览</span>
        </el-menu-item>
        <el-menu-item index="2">
          <i class="el-icon-folder-add"></i>
          <span slot="title">数据导入</span>
        </el-menu-item>
        <el-menu-item index="5">
          <i class="el-icon-folder-add"></i>
          <span slot="title">数据导出</span>
        </el-menu-item>
        <el-menu-item index="3">
          <i class="el-icon-edit-outline"></i>
          <span slot="title">图像标注</span>
        </el-menu-item>
        <el-menu-item index="4">
          <i class="el-icon-document"></i>
          <span slot="title">文件管理</span>
        </el-menu-item>
      </el-menu>
      <el-button v-if="!collapse" style="width: 20px;height: 50px;top: 50vh; padding: 0 0 0 5px;margin: 0 0 0 -10px;border-width: 0 2px 0 0"
                 size="mini" circle class="el-icon-caret-left" @click="collapseSide(true)"/>
      <el-button v-if="collapse" style="width: 20px;height: 50px;top: 50vh;padding: 0 0 0 5px;margin: 0 0 0 -10px;border-width: 0 2px 0 0"
                 size="mini" circle class="el-icon-caret-right" @click="collapseSide(false)"/>

    </el-aside>
    <el-main style="margin-left: 20px;padding: 0">

      <div>
        <DataInfoIndex ref="dataInfoIndex" v-if="currentIndex===1"/>
        <el-tabs style="padding: 0;" type="card" slot="title" v-if="currentIndex===2">
          <el-tab-pane label="添加信息">
            <AddPatient @confirm="confirmUpload" ref="addPatientDialog"/>
          </el-tab-pane>
          <el-tab-pane label="批量信息录入">
            <AddPatientBatch @confirm="confirmUpload"/>
          </el-tab-pane>
          <el-tab-pane label="批量影像上传">
            <AddImageBatch/>
          </el-tab-pane>
        </el-tabs>
        <UltrasonicAI :case-id="curCaseId" v-if="currentIndex===3&&flush&&curCaseId!==undefined"/>
        <div v-if="currentIndex===3" style="z-index: 99; position: absolute;bottom: 0"
             :style="{left:sideWidth+20+'px'}">
          <el-button v-if="this.curNum>0" @click="preCase" type="primary" plain circle class="el-icon-caret-left"/>
          <el-button @click="selectDialogShow=true" type="primary" plain circle class="el-icon-s-operation"/>
          <el-button @click="nextCase" type="primary" plain circle class="el-icon-caret-right"/>
        </div>
        <FileManage v-if="currentIndex===4"/>
        <DataExportTask v-if="currentIndex===5"/>
        <el-dialog
          title="筛选器"
          :visible.sync="selectDialogShow"
          width="30%"
        >
          <el-form label-width="80px" label-position="left">
            <el-form-item label="图像类型">
              <el-select style="width: 100%" v-model="queryParams.imageType" placeholder="请选择标注状态" clearable>
                <el-option
                  label="全部"
                  value=""
                />
                <el-option
                  label="病理图像"
                  value="0"
                />
                <el-option
                  label="超声图像"
                  value="1"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="数据集">
              <DataSetSelector style="width: 100%" :selectDataSet="selectDataSet"/>
            </el-form-item>
            <el-form-item label="标签">
              <TagSelector style="width: 100%" :selectTagObjects="selectTagObjects"/>
            </el-form-item>
            <el-form-item label="标注状态">
              <el-select style="width: 100%" v-model="queryParams.stateList" placeholder="请选择标注状态">
                <el-option
                  label="未标注"
                  value="0,1"
                />
              </el-select>
            </el-form-item>
          </el-form>
          <div style=" display: flex;align-items: center;justify-content: center;">
            <el-button size="small" type="primary" @click="confirmSelect">确认</el-button>
          </div>

        </el-dialog>
      </div>

    </el-main>
  </el-container>
</template>
<script>

import DataInfoIndex from "@/views/connection/DataInfoIndex.vue";
import TagEditor from "@/views/connection/TagEditor.vue";
import AddPatientBatch from "@/views/patient/patient/AddPatientBatch.vue";
import AddPatient from "@/views/patient/patient/AddPatient.vue";
import AddImageBatch from "@/views/patient/image/AddImageBatch.vue";
import UltrasonicAI from "@/views/ai/ultrasonic/index.vue";
import TagSelector from "@/views/connection/TagSelector.vue";
import DataSetSelector from "@/components/DataSet/DataSetSelector.vue";
import {listPatient, listPatientUnMarked} from "@/api/patient/patient";
import FileManage from "@/views/connection/FileManage.vue";
import DataExportPage from "@/views/connection/DataExportPage.vue";
import DataExportTask from "@/views/Data/DataExportTask.vue";
import {isNotNull} from "@/api/tool/data";

export default {
  name: 'MenuIndex',
  components: {
    DataExportTask,
    DataExportPage,
    FileManage,
    DataSetSelector,
    TagSelector, UltrasonicAI, AddImageBatch, AddPatient, AddPatientBatch, TagEditor, DataInfoIndex
  },
  data() {
    return {
      collapse: false,
      sideWidth: 150,
      currentIndex: 1,
      selectDialogShow: false,
      selectTagObjects: [],
      selectDataSet: {},
      curCaseId: undefined,
      queryParams: {
        stateList: "0,1",
        pageNum: 1,
        pageSize: 10,
        updateTime: undefined
      },
      curCaseList: [],
      curNum: 0,
      flush: true,
      totalPage: undefined,
      activeIndex: '1'
    }
  },
  mounted() {

    let index = parseInt(this.$route.params.id)
    if (index === undefined)
      index = 1
    this.activeIndex = index.toString()
    this.handleSelect(index)
    this.queryParams.updateTime = this.getCurrentDateTime()
  },
  methods: {
    getCurrentDateTime() {
      const currentDate = new Date();

      // 获取年、月、日、小时、分钟、秒
      const year = currentDate.getFullYear();
      const month = (currentDate.getMonth() + 1).toString().padStart(2, '0');
      const day = currentDate.getDate().toString().padStart(2, '0');
      const hours = currentDate.getHours().toString().padStart(2, '0');
      const minutes = currentDate.getMinutes().toString().padStart(2, '0');
      const seconds = currentDate.getSeconds().toString().padStart(2, '0');

      // 格式化日期时间
      return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`;
    }
    ,
    flushCase() {
      this.flush = false
      this.$nextTick(() => {
        this.flush = true
      })
    }
    ,
    preCase() {
      if (this.curNum <= 0) return
      this.curNum--
      this.curCaseId = this.curCaseList[this.curNum].id
      this.flushCase()
    },
    nextCase(e, num) {
      if (this.totalPage <= this.queryParams.pageNum) return;
      if (this.curCaseList.length <= this.curNum) {
        this.curNum = 0
        this.queryParams.pageNum++
        this.getNewBatchCase(() => {
          this.nextCase(undefined, 0)
        })
        return
      }
      if (num !== undefined)
        this.curNum = num
      else
        this.curNum++
      this.curCaseId = this.curCaseList[this.curNum].id
      this.flushCase()
    }
    ,
    collapseSide(_collapse) {
      this.collapse = _collapse
      if (this.collapse) {
        this.sideWidth = 70
      } else {
        this.sideWidth = 150
      }
    }
    ,
    handleSelect(index) {
      if (this.$route.params.id !== index) {
        console.log('connection/'+index)
        if(isNotNull(this.$route.params.id))
          this.$router.replace({ name: 'Connection', params: { id: index } })
      }
      this.currentIndex = parseInt(index)
      if (this.currentIndex === 3) {
        this.nextCase()
      }
    }
    ,
    confirmUpload() {
      // this.$refs.dataInfoIndex.getList()
      // this.currentIndex = 1
    }
    ,
    getNewBatchCase(callback) {
      listPatientUnMarked(this.queryParams).then(response => {
        if (response.code === 200) {
          this.totalPage = Math.ceil(response.total / this.queryParams.pageSize)
          this.curCaseList = response.rows
          if (callback !== undefined)
            callback()
        }
      })
    }
    ,
    saveCurParams() {

    }
    ,
    confirmSelect() {
      this.curCaseList = []
      this.curNum = 0
      this.queryParams.pageNum = 1
      this.totalPage = undefined
      this.queryParams.dataTagList = this.selectTagObjects.map(e => e.id)
      this.queryParams.dataSet = this.selectDataSet.id
      this.nextCase()
    }
  }
}
</script>

<style scoped lang="scss">
.el-menu-vertical-demo:not(.el-menu--collapse) {
  width: 200px;
  min-height: 400px;
}

.flod-container {
  width: 12px;
  height: 42px;
  top: 50vh;
  cursor: pointer;
  z-index: 101;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #b8babf;
  font-size: 8px;
  border-left: none;

}
</style>
