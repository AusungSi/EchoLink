<template>
  <div class="feature-view-shell">
    <div class="feature-view-table-wrap">
      <el-table
        ref="featureTable"
        :expand-row-keys="expendTask"
        row-key="id"
        v-loading="loading"
        :data="taskList"
        height="100%"
        class="feature-analysis-table"
        @expand-change="updateInfo"
      >
      <!-- 不使用 fixed：Element 会对 fixed 列单独渲染一张表，行高与主表极易不同步导致勾选列与任务行错位；整表单 tbody 即可对齐 -->
      <el-table-column type="selection" width="48" align="center"/>
      <el-table-column type="expand" width="44" align="center">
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
            taskTypeOption.find(e => e.id === scope.row.type) === undefined ? "未知" : taskTypeOption.find(e => e.id === scope.row.type).label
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
      <el-table-column label="操作" align="center" width="250" class-name="fixed-width">
        <template slot-scope="scope">
          <div id="judge">
            <el-button
              v-if="!(scope.row.state>0)"
              type="text"
              icon="el-icon-video-play"
              @click="handleStart(scope.row)"
            >运行
            </el-button>
            <el-divider v-if="!(scope.row.state>0)" direction="vertical"/>
            <el-button
              v-if="scope.row.state>0"
              type="text"
              icon="el-icon-video-play"
              @click="handleStart(scope.row)"
            >重新运行
            </el-button>
            <el-divider v-if="scope.row.state===100" direction="vertical"/>

            <el-button
              type="text"
              icon="el-icon-edit"
              @click="handleEdit(scope.row)"
            >配置
            </el-button>
            <el-divider v-if="scope.row.state===100" direction="vertical"/>

            <el-button
              v-if="scope.row.state===100"
              type="text"
              icon="el-icon-view"
              @click="handleViewer(scope.row)"
            >查看结果
            </el-button>
            <el-divider v-if="scope.row.state===100" direction="vertical"/>

            <el-button
              v-if="scope.row.state===100"
              type="text"
              icon="el-icon-download"
              @click="handleDownload(scope.row)"
            >下载CSV
            </el-button>
            <el-divider v-if="scope.row.state===100" direction="vertical"/>

            <el-button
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
          <el-button @click="showAddDialog = true" circle icon="el-icon-plus"/>
        </template>
      </el-table-column>
    </el-table>
    </div>
    <pagination
      class="feature-view-pager"
      :page-count="Math.ceil(total/queryParams.pageSize)"
      :page.sync="queryParams.pageNum"
      :limit.sync="queryParams.pageSize"
      @pagination="()=>getList()"
    />
    <el-dialog :visible.sync="showAddDialog">
      <el-form :model="newTask" label-width="88px">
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
    <el-dialog :visible.sync="showViewDialog" title="特征提取结果预览" width="90%" top="5vh">
      <div style="margin-bottom: 10px;">
        <el-button type="primary" @click="downloadCurrentCsv" icon="el-icon-download">下载当前结果</el-button>
        <span style="margin-left: 10px; color: #666;">提示：双击单元格可查看完整内容</span>
      </div>
      <Sheet style="height: 70vh" v-if="sheetData.length > 0" :data="sheetData"/>
      <div v-else style="text-align: center; padding: 50px; color: #999;">
        暂无数据
      </div>
    </el-dialog>
  </div>

</template>

<script>
import {createTask, deleteTaskById, getTaskById, listTask, listTaskResultByIds} from "@/api/task/task";
import {submitFeatureExtractionTask} from "@/api/feature/feature";

import Papa from "papaparse";
import Sheet from "@/views/feature/Sheet";
import {submitFeatureAnalysisTask} from "@/api/feature/analysis";


export default {
  name: "FeatureView",
  components: {Sheet},
  data() {
    return {
      progress: 0,
      queryParams: {taskType: 'feature-view'},
      sheetData: [],
      taskList: [],
      loading: false,
      total: 0,
      showAddDialog: false,
      timer: undefined,
      newTask: {
        name: undefined,
        type: 3,
        taskType: 'feature-view'
      },
      viewerSrc: undefined,
      showViewDialog: false,
      currentViewTask: null, // 当前查看结果的任务
      taskTypeOption: [{
        label: '特征分析',
        id: 3
      }
      ],
      expendTask: [],
      _featureTableResizeHandler: null,
      _featureTableResizeObserver: null
    }
  },
  mounted() {
    this.getList()
    this._featureTableResizeHandler = () => this.scheduleFeatureTableLayout()
    window.addEventListener('resize', this._featureTableResizeHandler)
    this.$nextTick(() => {
      this.scheduleFeatureTableLayout()
      const wrap = this.$el && this.$el.querySelector && this.$el.querySelector('.feature-view-table-wrap')
      if (wrap && typeof ResizeObserver !== 'undefined') {
        this._featureTableResizeObserver = new ResizeObserver(() => this.scheduleFeatureTableLayout())
        this._featureTableResizeObserver.observe(wrap)
      }
    })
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
    if (this._featureTableResizeHandler) {
      window.removeEventListener('resize', this._featureTableResizeHandler)
    }
    if (this._featureTableResizeObserver) {
      this._featureTableResizeObserver.disconnect()
    }
  },
  methods: {
    scheduleFeatureTableLayout() {
      this.$nextTick(() => {
        const t = this.$refs.featureTable
        if (t && typeof t.doLayout === 'function') {
          try {
            t.doLayout()
          } catch (e) {
            /* Element 表格在 flex+height:100% 下需强制同步 fixed 列 */
          }
        }
      })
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
        this.scheduleFeatureTableLayout()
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
      this.$router.push({path: "/feature/view/config/" + row.id})
    },
    handleStart(row) {
      submitFeatureAnalysisTask(row).then(response => {
        if (response.code === 200) {
          this.$modal.msgSuccess("任务已提交");
        } else {
          this.$modal.msgError("任务已在运行中")
        }
        this.getList()
      })

    },
    handleViewer(row) {
      // 在弹窗中预览CSV结果
      if (row.result && row.result.data) {
        this.parseAndShowCsvData(row.result.data, row.name, row);
      } else {
        // 如果没有本地结果数据，尝试从服务器获取
        this.fetchAndShowResult(row);
      }
    },

    parseAndShowCsvData(csvData, taskName, taskInfo = null) {
      this.sheetData = [];
      this.currentViewTask = taskInfo; // 保存当前任务信息
      const rhis = this;

      let dataToProcess = csvData;
      if (typeof csvData === 'string') {
        // 如果是字符串格式的CSV
        Papa.parse(csvData, {
          complete: res => {
            const arrs = res.data;
            const lastItem = arrs[arrs.length - 1] && arrs[arrs.length - 1].every(val => val === '');
            if (lastItem) arrs.pop();
            rhis.sheetData = arrs;
            rhis.showViewDialog = true;
          },
          error: err => {
            rhis.$message.error('CSV解析失败: ' + err.message);
          }
        });
      } else if (Array.isArray(csvData)) {
        // 如果已经是数组格式
        this.sheetData = csvData;
        this.showViewDialog = true;
      } else {
        this.$message.error('不支持的数据格式');
      }
    },

    fetchAndShowResult(row) {
      // 从服务器获取任务结果
      getTaskById({id: row.id}).then(response => {
        if (response.code === 200 && response.data.result) {
          let result;
          try {
            result = typeof response.data.result === 'string' ?
              JSON.parse(response.data.result) : response.data.result;
          } catch (e) {
            result = response.data.result;
          }

          if (result && result.data) {
            this.parseAndShowCsvData(result.data, row.name, row);
          } else {
            this.$message.warning('暂无结果数据');
          }
        } else {
          this.$message.error('获取结果失败');
        }
      }).catch(err => {
        this.$message.error('获取结果失败: ' + err.message);
      });
    },

    handleDownload(row) {
      if (row.result && row.result.data) {
        this.downloadCsvData(row.result.data, row.name);
      } else {
        // 如果没有本地结果数据，尝试从服务器获取
        getTaskById({id: row.id}).then(response => {
          if (response.code === 200 && response.data.result) {
            let result;
            try {
              result = typeof response.data.result === 'string' ?
                JSON.parse(response.data.result) : response.data.result;
            } catch (e) {
              result = response.data.result;
            }

            if (result && result.data) {
              this.downloadCsvData(result.data, row.name);
            } else {
              this.$message.warning('暂无结果数据可下载');
            }
          } else {
            this.$message.error('获取下载数据失败');
          }
        }).catch(err => {
          this.$message.error('获取下载数据失败: ' + err.message);
        });
      }
    },

    downloadCsvData(csvData, taskName) {
      let csvContent = '';

      if (typeof csvData === 'string') {
        csvContent = csvData;
      } else if (Array.isArray(csvData)) {
        // 将数组转换为CSV字符串
        csvContent = csvData.map(row => {
          if (Array.isArray(row)) {
            return row.map(cell => {
              // 处理包含逗号或引号的单元格
              if (typeof cell === 'string' && (cell.includes(',') || cell.includes('"'))) {
                return '"' + cell.replace(/"/g, '""') + '"';
              }
              return cell;
            }).join(',');
          }
          return row;
        }).join('\n');
      } else {
        this.$message.error('不支持的数据格式');
        return;
      }

      // 添加BOM以支持中文
      const BOM = '\uFEFF';
      const blob = new Blob([BOM + csvContent], {type: 'text/csv;charset=utf-8'});

      // 创建下载链接
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${taskName || 'feature_extraction_result'}_${new Date().getTime()}.csv`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);

      this.$message.success('CSV文件下载成功');
    },

    downloadCurrentCsv() {
      if (this.sheetData.length > 0 && this.currentViewTask) {
        this.downloadCsvData(this.sheetData, this.currentViewTask.name);
      } else {
        this.$message.warning('当前没有可下载的数据');
      }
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
      this.scheduleFeatureTableLayout()
      return true
    },
    renderedHandler() {
      console.log("渲染完成")
    },
  }
}
</script>

<style lang="scss" scoped>
@import "~@/assets/styles/variables.scss";

/* 全页与插件壳同色；表格 flex 铺满，避免 height:80% 留下大块发黑空隙 */
.feature-view-shell {
  min-height: 100vh;
  height: 100vh;
  box-sizing: border-box;
  background-color: $shell-bg-card;
  border: 1px solid $shell-container-border;
  border-radius: 10px;
  display: flex;
  flex-direction: column;
  padding: 8px 12px 12px;
  color: $shell-text-primary;
}

.feature-view-table-wrap {
  flex: 1;
  min-height: 0;
  overflow: hidden;
  border: 1px solid $shell-cyan-glow-border;
  border-radius: 8px;
}

/* 外圈圆角由容器承担，表格外框避免重复 */
.feature-view-shell ::v-deep .feature-analysis-table.el-table {
  border: none;
  box-shadow: none;
}

/* 同一表格内统一单元格上下内边距，避免某列「看起来」行高不一 */
.feature-view-shell ::v-deep .feature-analysis-table.el-table th.el-table__cell,
.feature-view-shell ::v-deep .feature-analysis-table.el-table td.el-table__cell {
  padding-top: 12px !important;
  padding-bottom: 12px !important;
}

.feature-view-shell ::v-deep .feature-analysis-table .el-table-column--selection .cell,
.feature-view-shell ::v-deep .feature-analysis-table .el-table-column--expand .cell {
  text-align: center;
  line-height: 1;
}

.feature-view-pager {
  flex-shrink: 0;
  margin-top: 8px;
}
</style>
