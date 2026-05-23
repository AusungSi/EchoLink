<template>
  <div style="height: 100%">
    <div v-if="!showConfig" style="height: 100vh">
      <el-table :expand-row-keys="expendTask" row-key="id" ref="multipleTable" v-loading="loading" :data="taskList"
                height="80%" @expand-change="updateInfo">
        <el-table-column  type="selection"/>
        <el-table-column align="center" type="expand">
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
                <el-progress
                  style="align-items: center;justify-content: center;text-align: center;left: 50px;padding-right: 100px"
                  v-if="scope.row.state!=null&&scope.row.state<100" :percentage="scope.row.state"></el-progress>

              </el-timeline>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="任务名" align="center" prop="name"/>
        <el-table-column label="任务类型" align="center" prop="type">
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
        <el-table-column label="操作" align="center" width="250" class-name="small-padding fixed-width">
          <template slot-scope="scope">
            <div id="judge">
              <el-button
                v-if="!(scope.row.state>0)"
                size="mini"
                type="text"
                icon="el-icon-video-play"
                @click="handleStart(scope.row)"
              >运行
              </el-button>
              <el-divider v-if="!(scope.row.state>0)" direction="vertical"/>
              <el-button
                v-if="scope.row.state>0"
                size="mini"
                type="text"
                icon="el-icon-video-play"
                @click="handleStart(scope.row)"
              >重新运行
              </el-button>
              <el-divider v-if="scope.row.state===100" direction="vertical"/>

              <el-button
                size="mini"
                type="text"
                icon="el-icon-edit"
                @click="handleEdit(scope.row)"
              >配置
              </el-button>
              <el-divider v-if="scope.row.state===100" direction="vertical"/>


              <el-button
                v-if="scope.row.state===100"
                size="mini"
                type="text"
                icon="el-icon-view"
                @click="handleDownload(scope.row)"
              >下载
              </el-button>
              <el-divider v-if="scope.row.state===100" direction="vertical"/>
              <el-button
                size="mini"
                type="text"
                icon="el-icon-delete"
                @click="handleDelete(scope.row)"
              >删除
              </el-button>
            </div>
          </template>
        </el-table-column>
        <el-table-column width="60">
          <template slot="header" slot-scope="scope">
            <el-button @click="showAddDialog = true;newTask.name='export-'+uuid(4,16)" circle icon="el-icon-plus"/>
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

          <el-form-item label="任务类型" prop="taskType">
            <el-select v-model="newTask.type" style="width: 100%">
              <el-option
                v-for="label in taskTypeOption"
                :label="label.label"
                :value="label.id"
              >
              </el-option>
            </el-select>
          </el-form-item>

          <el-form-item align="center">
            <el-button type="primary" @click="addTask">确认</el-button>
          </el-form-item>
        </el-form>
      </el-dialog>
      <el-dialog :visible.sync="showViewDialog">
        <Sheet style="height: 80vh" v-if="true" :data="sheetData"/>
      </el-dialog>
    </div>
    <DataExportPage @confirm="showConfig = false;curTask=undefined" :default-task-i-d="curTask" v-if="showConfig"/>
  </div>

</template>

<script>
import {
  creatDownloadTask,
  createFileExportTask,
  createTask,
  deleteTaskById,
  getTaskById,
  listTask,
  listTaskResultByIds
} from "@/api/task/task";
import {submitFeatureExtractionTask} from "@/api/feature/feature";

import Papa from "papaparse";
import Sheet from "@/views/feature/Sheet.vue";
import {submitFeatureAnalysisTask} from "@/api/feature/analysis";
import DataExportPage from "@/views/connection/DataExportPage.vue";


export default {
  name: "DataExportTask",
  components: {DataExportPage, Sheet},
  data() {
    return {
      showConfig:false,
      progress: 0,
      queryParams: {taskType: 'data-export'},
      sheetData: [],
      taskList: [],
      loading: false,
      total: 0,
      curTask:undefined,
      showAddDialog: false,
      timer: undefined,
      newTask: {
        name: undefined,
        type: 4,
        taskType: 'data-export'
      },
      viewerSrc: undefined,
      showViewDialog: false,
      taskTypeOption: [{
        label: '数据导出',
        id: 4
      }
      ],
      expendTask: []
    }
  },
  mounted() {
    this.getList()
    this.timer = setInterval(() => {
      if (this.expendTask.length === 0) return
      listTaskResultByIds({ids: this.expendTask}).then(response => {
        if (response.code === 200) {
          for (let i = 0; i < response.data.length; i++) {
            try {
              response.data[i].logs = JSON.parse(response.data[i].logs)
              response.data[i].result = JSON.parse(response.data[i].result)
              let index = this.taskList.findIndex(e => e.id === response.data[i].id)
              console.log(index)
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
    uuid(len, radix) {
      const chars = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'.split('');
      let uuid = [], i;
      radix = radix || chars.length;

      if (len) {
        // Compact form
        for (i = 0; i < len; i++) uuid[i] = chars[0 | Math.random()*radix];
      } else {
        // rfc4122, version 4 form
        let r;

        // rfc4122 requires these characters
        uuid[8] = uuid[13] = uuid[18] = uuid[23] = '-';
        uuid[14] = '4';

        // Fill in random data.  At i==19 set the high bits of clock sequence as
        // per rfc4122, sec. 4.1.5
        for (i = 0; i < 36; i++) {
          if (!uuid[i]) {
            r = 0 | Math.random()*16;
            uuid[i] = chars[(i === 19) ? (r & 0x3) | 0x8 : r];
          }
        }
      }

      return uuid.join('');
    },

    getList() {
      this.loading = true
      listTask(this.queryParams).then(response => {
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
      this.curTask = row
      this.showConfig = true
      // this.$router.replace({path: "/connection/data/export/config/" + row.id})
    },
    handleStart(row) {
      console.log(row)
     createFileExportTask(row).then(response=>{
       if(response.code===200){
         this.$message( '提交成功');
       }
     })

    },
    handleViewer(row) {
      this.$router.push({path: 'view/result/' + row.id})

    },
    handleDownload(row) {
      console.log(row)
      let link = document.createElement('a')
      link.href = '/python/tasks/download?id='+row.id+'&name='+row.name
      link.click()
      // creatDownloadTask(row).then(response=>{
      //     const blob = new Blob([row.result[0].data.data], {type: 'text/csv,charset=UTF-8'})
      //
      //   }
      // )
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
