<template>
  <!-- Legacy task view retained for compatibility; new jobs use WorkflowWorkspace. -->
  <div style="height: 100%">
    <el-table @current-change="handleCurrentChange" :highlight-current-row="!multiSelect"
              :row-key="(row)=>{return row.id}" ref="multipleTable" v-loading="loading" :data="taskList"
              height="80%" @expand-change="updateInfo">
      <el-table-column v-if="multiSelect" fixed type="selection"/>
      <el-table-column v-if="showLog" type="expand">
        <template slot-scope="scope">
          <div style="width: 100%">


            <el-timeline style="height: 200px;overflow-y: auto" :reverse="true"
                         v-if="scope.row.logs &&scope.row.logs.data">
              <el-timeline-item v-for="(log,index) in scope.row.logs.data" :timestamp="log.time" :key="index"
                                placement="top">
                <el-tag v-if="log.type==='sys'">{{ log.data }}</el-tag>

                <el-tag v-if="log.type==='info'" type="info">{{ log.data }}</el-tag>
                <el-tag v-if="log.type==='error'" type="danger">{{ log.data }}</el-tag>
              </el-timeline-item>
            </el-timeline>
            <el-progress
              style="align-items: center;justify-content: center;text-align: center;left: 50px;padding-right: 100px"
              v-if="scope.row.state!=null&&scope.row.state<100" :percentage="scope.row.state"></el-progress>
          </div>
        </template>

      </el-table-column>
      <el-table-column label="任务名" align="center" prop="name"/>
<!--      taskTypeOption.find(e => e.id === scope.row.taskType) === undefined ? "未知" : taskTypeOption.find(e => e.id === scope.row.taskType)-->

      <el-table-column label="任务类型" align="center" prop="taskType">
        <template slot-scope="scope">
          {{
            scope.row.taskType
          }}
        </template>
      </el-table-column>
      <el-table-column label="创建时间" align="center" prop="createTime" width="180">
        <template slot-scope="scope">
          <span>{{ parseTime(scope.row.createTime) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="运行状态" align="center" prop="state">
        <template slot-scope="scope">
          <el-tag :type="getState(scope.row.state).tagType">{{ getState(scope.row.state).name }}</el-tag>
        </template>
      </el-table-column>
      <!--      <el-table-column label="操作者" align="center" prop="userName" />-->
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width">
        <template slot-scope="scope">
          <div id="judge">
            <el-button
              v-if="!(scope.row.state>0)&&allowOperation.includes('run')"
              size="mini"
              type="text"
              icon="el-icon-video-play"
              @click="handleStart(scope.row)"
            >运行
            </el-button>
            <el-divider v-if="!(scope.row.state>0)" direction="vertical"/>
            <el-button
              v-if="scope.row.state>0&&allowOperation.includes('run')"
              size="mini"
              type="text"
              icon="el-icon-video-play"
              @click="handleStart(scope.row)"
            >重新运行
            </el-button>
            <el-divider v-if="scope.row.state===100&&allowOperation.includes('run')" direction="vertical"/>

            <el-button
              v-if="allowOperation.includes('config')"
              size="mini"
              type="text"
              icon="el-icon-edit"
              @click="handleEdit(scope.row)"
            >配置
            </el-button>
            <el-divider v-if="scope.row.state===100&&allowOperation.includes('config')" direction="vertical"/>

            <el-button
              v-if="scope.row.state===100&&allowOperation.includes('view')"
              size="mini"
              type="text"
              icon="el-icon-view"
              @click="handleViewer(scope.row)"
            >查看结果
            </el-button>
            <!--            <el-divider v-if="scope.row.state===100&&allowOperation.includes('config')" direction="vertical"/>-->
            <!--            <el-button-->
            <!--              v-if="scope.row.state===100&&allowOperation.includes('view')"-->
            <!--              size="mini"-->
            <!--              type="text"-->
            <!--              icon="el-icon-view"-->
            <!--              @click="handleFeatureAnalysis(scope.row)"-->
            <!--            >分析-->
            <!--            </el-button>-->

            <el-divider v-if="scope.row.state===100&&allowOperation.includes('delete')" direction="vertical"/>
            <el-button
              size="mini"
              type="text"
              icon="el-icon-delete"
              v-if="allowOperation.includes('delete')"
              @click="handleDelete(scope.row)"
            >删除
            </el-button>

          </div>
        </template>
      </el-table-column>
      <el-table-column width="60">
        <template slot="header" slot-scope="scope">
          <el-button @click="showAddDialog = true" circle icon="el-icon-plus"/>
        </template>
      </el-table-column>
    </el-table>
    <pagination
      :page-count="Math.ceil(total/queryParams.pageSize)"
      :page.sync="queryParams.pageNum"
      :limit.sync="queryParams.pageSize"
      @pagination="()=>getList()"
    />
    <el-dialog :visible.sync="showAddDialog">
      <el-form :model="newTask" label-width="80px" size="small">
        <el-form-item label="任务名称" prop="name">
          <el-input v-model="newTask.name" placeholder="请输入任务名称"/>
        </el-form-item>

        <!--        <el-form-item label="任务类型" prop="taskType">-->
        <!--          <el-select v-model="newTask.type" style="width: 100%">-->
        <!--            <el-option-->
        <!--              v-for="label in taskTypeOption"-->
        <!--              :label="label.label"-->
        <!--              :value="label.id"-->
        <!--            >-->
        <!--            </el-option>-->
        <!--          </el-select>-->
        <!--        </el-form-item>-->

        <el-form-item align="center">
          <el-button type="primary" @click="addTask">确认</el-button>
        </el-form-item>
      </el-form>
    </el-dialog>
    <el-dialog :visible.sync="showViewDialog">
      <el-tabs style="height: 100%" v-model="activeName" type="card">
        <el-tab-pane style="height: 100%" v-if="sheetDataUS.length!==0" label="US" name="US">
          <Sheet style="height: 100%" v-if="true" :data="sheetDataUS" :index="usIndex"
                 @handleDownloadIndex="handleDownloadIndex"/>
        </el-tab-pane>
        <el-tab-pane style="height: 100%" v-if="sheetDataPARA.length!==0" label="PARA" name="PARA">
          <Sheet style="height: 100%" v-if="true" :data="sheetDataPARA" :index="paraIndex"
                 @handleDownloadIndex="handleDownloadIndex"/>
        </el-tab-pane>
        <el-tab-pane style="height: 100%" v-if="sheetDataCEUS.length!==0" label="CEUS" name="CEUS">
          <Sheet style="height: 100%" v-if="true" :data="sheetDataCEUS" :index="ceusIndex"
                 @handleDownloadIndex="handleDownloadIndex"/>
        </el-tab-pane>
      </el-tabs>
    </el-dialog>
  </div>

</template>

<script>
import {createTask, deleteTaskById, getTaskById, listTask, listTaskResultByIds} from "@/api/task/task";
import {submitFeatureExtractionTask} from "@/api/feature/feature";

import Papa from "papaparse";
import Sheet from "@/views/feature/Sheet";
import {nextTick} from "@vue/composition-api";
import DataSetSelector from "@/components/DataSet/DataSetSelector.vue";


export default {
  name: "TaskManager",
  components: {Sheet},
  props: {
    update: {
      type: Boolean,
      default: true
    },
    filter: {
      type: Object,
      default: () => ({})
    },
    allowOperation: {
      type: Array,
      default: () => (['run', 'config', 'delete', 'view', 'download'])
    },
    showLog: {
      type: Boolean,
      default: true
    },
    multiSelect: {
      type: Boolean,
      default: true
    }

  },
  watch: {
    taskList: {
      handler: function () {
        this.$refs.multipleTable.setCurrentRow()
        this.$nextTick(() => {
          for (let j = 0; j < this.selectIds.length; j++) {
            let index = this.taskList.findIndex(e => {
              return e.id === this.selectIds[j]
            })
            if (index !== -1) {
              this.$refs.multipleTable.setCurrentRow(this.taskList[index]);
            }
          }
        })
      }
    }
  },
  data() {
    return {
      progress: 0,
      activeName: "US",
      queryParams: {
        taskType: 'feature-extract'
      },
      sheetDataUS: [],
      sheetDataPARA: [],
      sheetDataCEUS: [],
      viewRow: undefined,
      usIndex: undefined,
      paraIndex: undefined,
      ceusIndex: undefined,
      taskList: [],
      loading: false,
      total: 0,
      showAddDialog: false,
      timer: undefined,
      newTask: {
        name: undefined,
        type: 0,
        taskType: 'feature-extract'
      },
      viewerSrc: undefined,
      showViewDialog: false,
      taskTypeOption: [{
        label: 'Radiomics特征提取',
        id: 0
      },
        {
          label: '影像组学特征提取',
          id: 1
        }],
      expendTask: [],
      selectIds: [],
      showMode: undefined,
    }
  },
  mounted() {
    this.selectIds = []
    this.getList()
    if (this.update)
      this.timer = setInterval(() => {
        if (this.expendTask.length === 0) return
        listTaskResultByIds({ids: this.expendTask}).then(response => {
          if (response.code === 200) {
            for (let i = 0; i < response.data.length; i++) {
              try {
                response.data[i].logs = JSON.parse(response.data[i].logs)
                response.data[i].result = JSON.parse(response.data[i].result)
                let index = this.taskList.findIndex(e => e.id === response.data[i].id)
                if (index !== -1) {
                  try {
                    response.data[i].logs = JSON.parse(response.data[i].logs)
                    response.data[i].result = JSON.parse(response.data[i].result)
                  } catch (e) {
                  }
                  this.taskList[index].state = response.data[i].state
                  this.taskList[index].result = response.data[i].result
                  this.taskList[index].logs = response.data[i].logs
                }

              } catch (e) {
              }
            }
          }
        })
      }, 3000)
  },
  destroyed() {
    if (this.timer !== undefined) {
      clearInterval(this.timer)
    }
  },
  methods: {
    handleFeatureAnalysis(row) {
      let newTask = {input: row.result}
      createTask(newTask).then(response => {
      })
    },
    handleCurrentChange(row) {
      this.$emit("select", row)
    },
    selectItem(id) {
      this.selectIds.push(id)
      let index = this.taskList.findIndex(e => e.id === id)
      if (index !== -1) {
        this.$nextTick(() => {
          this.$refs.multipleTable.setCurrentRow(this.taskList[index]);
        })
      }
    },
    getList() {
      this.loading = true
      listTask(Object.assign(this.queryParams, this.filter)).then(response => {
        if (response.code === 200) {
          for (let i = 0; i < response.rows.length; i++) {
            try {
              response.rows[i].logs = JSON.parse(response.rows[i].logs)
              response.rows[i].result = JSON.parse(response.rows[i].result)

            } catch (e) {

            }
          }

        }
        this.taskList = response.rows
        this.total = response.total;
        this.loading = false

      })
    },
    addTask() {
      createTask(this.newTask).then(response => {
        this.getList()
        this.showAddDialog = false
      })
    },
    getState(state) {
      if (state === 0 || state === undefined || state === null) return {name: "未开始", type: 0, tagType: 'info'}
      else if (state > 0 && state < 100) return {name: "运行中", type: 1, tagType: 'warning'}
      else if (state === 100) return {name: "已完成", type: 2, tagType: 'success'}
      else return {name: "异常终止", type: 3, tagType: 'danger'}

    },
    handleEdit(row) {
      this.$router.push({path: "/feature/config/" + row.id})
    },
    handleStart(row) {
      submitFeatureExtractionTask(row).then(response => {
        if (response.code === 200) {
          this.$modal.msgSuccess("任务已提交");
        } else {
          this.$modal.msgError("任务已在运行中")
        }
        this.getList()
      })

    },
    handleViewer(row) {
      this.sheetDataUS = []
      this.sheetDataPARA = []
      this.sheetDataCEUS = []
      this.viewRow = row
      for (let i = 0; i < row.result.length; i++) {
        const blob = new Blob([row.result[i].data.data], {type: 'text/csv,charset=UTF-8'})
        const that = this

        let maxLine = 10
        Papa.parse(blob, {
          download: false,
          complete: res => {
            let array = res.data.slice(0, maxLine)
            const lastItem = array[array.length - 1].every(val => val === '')
            lastItem && array.pop()
            array = array.map((e)=>{
              let keys = Object.keys(e);
              let numToDelete = 10; // 要删除的属性的数量
              let object = {}
              for (let i = 0; i<numToDelete&&i<keys.length; i++) {
                object[i] = e[keys[i]]
              }
              return object
            })
            if (row.result[i].data.mode === 'US') {
              that.usIndex = i
              that.sheetDataUS = array
            }
            if (row.result[i].data.mode === 'PARA') {
              that.paraIndex = i
              that.sheetDataPARA = array
            }
            if (row.result[i].data.mode === 'CEUS') {
              that.ceusIndex = i
              that.sheetDataCEUS = array
            }
            that.isCsv = true
          }
        })
      }
      this.showViewDialog = true

    },
    handleDelete(row) {
      this.$confirm('此操作将永久删除此任务数据和结果, 是否继续?', '提示', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(() => {
        deleteTaskById(row.id).then(response => {
          if (response.code === 200) {
            this.getList()
            this.$modal.msgSuccess("删除成功");
          }
        })
      }).catch(() => {
        this.$message({
          type: 'info',
          message: '已取消删除'
        });
      })
    },
    handleDownload(row) {
      const blob = new Blob([row.result[0].data.data], {type: 'text/csv,charset=UTF-8'})
      this.sheetData = []
      const rhis = this
      Papa.parse(blob, {
        download: false,
        complete: res => {
          const arrs = res.data
          const lastItem = arrs[arrs.length - 1].every(val => val === '')
          lastItem && arrs.pop()
          rhis.sheetData = arrs
          rhis.isCsv = true

        }
      })
      this.viewerSrc = URL.createObjectURL(blob)
      let link = document.createElement('a')
      link.href = this.viewerSrc
      link.click()
    },
    handleDownloadIndex(index) {
      const blob = new Blob([this.viewRow.result[0].data.data], {type: 'text/csv,charset=UTF-8'})
      this.sheetData = []
      const rhis = this
      Papa.parse(blob, {
        download: false,
        complete: res => {
          const arrs = res.data
          const lastItem = arrs[arrs.length - 1].every(val => val === '')
          lastItem && arrs.pop()
          rhis.sheetData = arrs
          rhis.isCsv = true

        }
      })
      this.viewerSrc = URL.createObjectURL(blob)
      let link = document.createElement('a')
      link.href = this.viewerSrc
      link.click()
    },
    updateInfo(row, expanded) {
      this.expendTask = expanded.map(function (obj) {
        return obj.id;
      })
      getTaskById({id: row.id}).then(response => {
        let index = this.taskList.findIndex(e => e.id === response.data.id)
        if (index !== -1) {
          try {
            response.data.logs = JSON.parse(response.data.logs)
            response.data.result = JSON.parse(response.data.result)
          } catch (e) {

          }
          Object.assign(this.taskList[index], response.data)
        }
      })
      return true
    },
    renderedHandler() {
      console.log("渲染完成")
    },
  }
}
</script>

<style scoped>

</style>
