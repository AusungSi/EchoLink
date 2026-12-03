<template>
  <!-- Legacy task view retained for compatibility; new jobs use WorkflowWorkspace. -->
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
      <!-- 展开行与 Element fixed 列是双表渲染，展开后主从行高极易不同步（见官方 issue）；此处不用 fixed，整行同一表体才可对齐 -->
      <el-table-column type="selection" width="52" align="center"/>
      <el-table-column type="expand" width="46" align="center">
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
      <el-table-column label="操作" align="center" width="250" class-name="small-padding fixed-width">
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
    <el-dialog
      custom-class="echolink-shell-dialog"
      :visible.sync="showAddDialog"
      title="新建任务"
      width="440px"
      append-to-body
    >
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
    <el-dialog
      custom-class="echolink-shell-dialog echolink-shell-dialog--wide"
      :visible.sync="showViewDialog"
      title="分析结果预览"
      width="90%"
      top="5vh"
      append-to-body
      @closed="onResultDialogClosed"
    >
      <div class="feature-result-toolbar">
        <el-button type="primary" @click="downloadCurrentCsv" icon="el-icon-download">下载当前表格(CSV)</el-button>
        <span class="echolink-dialog-hint">「数据表」页可双击单元格查看完整内容；「分析图表」点击图片可在弹窗中放大查看。</span>
      </div>
      <el-tabs v-model="resultViewTab" class="feature-result-tabs">
        <el-tab-pane label="数据表" name="sheet">
          <Sheet v-if="sheetData.length > 0" class="feature-result-sheet" :data="sheetData"/>
          <div v-else class="feature-result-empty">暂无表格数据</div>
        </el-tab-pane>
        <el-tab-pane label="分析图表" name="plots">
          <div v-if="analysisPlots.length > 0" class="feature-result-plots feature-result-plots--grid">
            <div
              v-for="(p, idx) in analysisPlots"
              :key="idx + '-' + p.file"
              class="feature-result-plot-block"
            >
              <div class="feature-result-plot-title">{{ p.label }}</div>
              <div
                class="feature-result-plot-img-wrap"
                :class="{ 'feature-result-plot-img-wrap--clickable': !plotFailed(p.file) && plotDisplaySrc(p.file) }"
                @click="openPlotPreview(p)"
              >
                <img
                  v-show="!plotFailed(p.file)"
                  :src="plotDisplaySrc(p.file)"
                  class="feature-result-plot-img"
                  :alt="p.label"
                  @error="onPlotImgError(p)"
                />
                <div v-if="plotFailed(p.file)" class="feature-result-plot-error">
                  图片无法显示（请确认 Python 服务已启动且可访问 /python 代理；若为超大图或损坏文件，请到输出目录打开）
                </div>
              </div>
            </div>
          </div>
          <el-empty
            v-else
            description="暂无图表：任务未完成、R 跳过绘图，或任务在升级前已完成（可重新运行后查看）"
            :image-size="72"
          />
        </el-tab-pane>
      </el-tabs>
    </el-dialog>
    <el-dialog
      custom-class="echolink-shell-dialog echolink-shell-dialog--plot-preview"
      :visible.sync="plotPreviewVisible"
      :title="plotPreviewTitle"
      width="90%"
      append-to-body
      top="3vh"
      @closed="plotPreviewSrc = ''"
    >
      <div class="feature-plot-preview-body">
        <img v-if="plotPreviewSrc" :src="plotPreviewSrc" class="feature-plot-preview-img" alt=""/>
      </div>
    </el-dialog>
  </div>

</template>

<script>
import {createTask, deleteTaskById, getTaskById, listTask, listTaskResultByIds} from "@/api/task/task";
import {submitFeatureExtractionTask} from "@/api/feature/feature";
import {getToken} from "@/utils/auth";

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
      resultViewTab: 'sheet',
      resultOutputPath: '',
      analysisPlots: [],
      _plotCacheBust: 0,
      plotBlobSrc: {},
      plotBlobTried: {},
      plotFailedByFile: {},
      plotPreviewVisible: false,
      plotPreviewSrc: '',
      plotPreviewTitle: '',
      taskTypeOption: [{
        label: '特征分析',
        id: 3
      }
      ],
      expendTask: [],
      _featureTableResizeHandler: null,
      _featureTableResizeObserver: null,
      _featureTableBodyResizeObserver: null,
      _featureTableLayoutDebounce: null
    }
  },
  mounted() {
    this.getList()
    if (this.detectSlicerEnvironment()) {
      document.documentElement.setAttribute('data-slicer-ui', 'true')
    }
    this._featureTableResizeHandler = () => this.scheduleFeatureTableLayout()
    window.addEventListener('resize', this._featureTableResizeHandler)
    this.$nextTick(() => {
      this.scheduleFeatureTableLayout()
      const wrap = this.$el && this.$el.querySelector && this.$el.querySelector('.feature-view-table-wrap')
      if (wrap && typeof ResizeObserver !== 'undefined') {
        this._featureTableResizeObserver = new ResizeObserver(() => this.scheduleFeatureTableLayout())
        this._featureTableResizeObserver.observe(wrap)
      }
      const table = this.$refs.featureTable
      const bodyWrap = table && table.$el && table.$el.querySelector('.el-table__body-wrapper')
      if (bodyWrap && typeof ResizeObserver !== 'undefined') {
        this._featureTableBodyResizeObserver = new ResizeObserver(() => this.scheduleFeatureTableLayoutDebounced())
        this._featureTableBodyResizeObserver.observe(bodyWrap)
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
          this.$nextTick(() => this.scheduleFeatureTableLayout())
        }
      })
    }, 3000)
  },
  destroyed() {
    document.documentElement.removeAttribute('data-slicer-ui')
    if (this.timer !== undefined) {
      clearInterval(this.timer)
    }
    if (this._featureTableResizeHandler) {
      window.removeEventListener('resize', this._featureTableResizeHandler)
    }
    if (this._featureTableResizeObserver) {
      this._featureTableResizeObserver.disconnect()
    }
    if (this._featureTableBodyResizeObserver) {
      this._featureTableBodyResizeObserver.disconnect()
    }
    if (this._featureTableLayoutDebounce) {
      clearTimeout(this._featureTableLayoutDebounce)
    }
    this.revokePlotBlobUrls()
  },
  methods: {
    detectSlicerEnvironment() {
      const ua = navigator.userAgent
      return (
        ua.includes('QtWebEngine') ||
        ua.includes('Qt/') ||
        typeof window.qt !== 'undefined' ||
        window.location.href.includes('127.0.0.1') ||
        window.location.href.includes('localhost:80')
      )
    },
    scheduleFeatureTableLayoutDebounced() {
      if (this._featureTableLayoutDebounce) clearTimeout(this._featureTableLayoutDebounce)
      this._featureTableLayoutDebounce = setTimeout(() => {
        this._featureTableLayoutDebounce = null
        this.scheduleFeatureTableLayout()
      }, 32)
    },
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
    /** 任务 result 为 JSON 数组 [{ time, data }]，智能分析/特征提取的 data 为 { mode, path, data: CSV字符串 } */
    extractFeatureResultCsv(result) {
      if (result == null) return null;
      let r = result;
      if (typeof r === 'string') {
        try {
          r = JSON.parse(r);
        } catch (e) {
          return null;
        }
      }
      if (!Array.isArray(r) || r.length === 0) return null;
      const last = r[r.length - 1];
      const d = last && last.data;
      if (d == null) return null;
      if (typeof d === 'object' && typeof d.data === 'string') {
        return d.data;
      }
      return null;
    },
    /** 智能分析结果里除 CSV 外的输出目录与图表列表（后端 _save_feature_analysis_task_result 写入） */
    extractFeatureResultMeta(result) {
      if (result == null) return { path: null, plotFiles: [] };
      let r = result;
      if (typeof r === 'string') {
        try {
          r = JSON.parse(r);
        } catch (e) {
          return { path: null, plotFiles: [] };
        }
      }
      if (!Array.isArray(r) || r.length === 0) return { path: null, plotFiles: [] };
      const last = r[r.length - 1];
      const d = last && last.data;
      if (d == null || typeof d !== 'object') return { path: null, plotFiles: [] };
      const path = typeof d.path === 'string' ? d.path.replace(/\\/g, '/') : null;
      const plotFiles = Array.isArray(d.plotFiles) ? d.plotFiles : [];
      return { path, plotFiles };
    },
    plotFailed(file) {
      return !!(file && this.plotFailedByFile[file]);
    },
    plotDisplaySrc(file) {
      if (!file) return '';
      if (this.plotBlobSrc[file]) return this.plotBlobSrc[file];
      return this.plotImageUrl(file);
    },
    plotImageUrl(relPath) {
      if (!this.resultOutputPath || !relPath) return '';
      let base = String(this.resultOutputPath).replace(/\\/g, '/').trim();
      const lower = base.toLowerCase();
      const om = 'output/';
      const oi = lower.indexOf(om);
      if (oi >= 0) {
        base = base.slice(oi).replace(/^\/+/, '');
      } else {
        base = base.replace(/^\/+/, '');
      }
      const rel = String(relPath)
        .replace(/\\/g, '/')
        .split('/')
        .filter(Boolean)
        .map((s) => encodeURIComponent(s))
        .join('/');
      return `/python/images/${base}/${rel}?t=${this._plotCacheBust}`;
    },
    async onPlotImgError(p) {
      const k = p && p.file;
      if (!k || this.plotFailedByFile[k]) return;
      if (this.plotBlobSrc[k]) {
        try {
          URL.revokeObjectURL(this.plotBlobSrc[k]);
        } catch (e) { /* ignore */ }
        this.$delete(this.plotBlobSrc, k);
        this.$set(this.plotFailedByFile, k, true);
        return;
      }
      if (!this.plotBlobTried[k]) {
        this.$set(this.plotBlobTried, k, true);
        const url = this.plotImageUrl(k);
        try {
          const headers = {};
          const t = getToken();
          if (t) headers['Authorization'] = 'Bearer ' + t;
          const r = await fetch(url, {headers, credentials: 'include'});
          if (!r.ok) {
            this.$set(this.plotFailedByFile, k, true);
            return;
          }
          const blob = await r.blob();
          const ct = (blob.type || '').toLowerCase();
          if (!ct.startsWith('image/')) {
            this.$set(this.plotFailedByFile, k, true);
            return;
          }
          this.$set(this.plotBlobSrc, k, URL.createObjectURL(blob));
        } catch (e) {
          this.$set(this.plotFailedByFile, k, true);
        }
        return;
      }
      this.$set(this.plotFailedByFile, k, true);
    },
    openPlotPreview(p) {
      if (!p || !p.file || this.plotFailed(p.file)) return;
      const src = this.plotDisplaySrc(p.file);
      if (!src) return;
      this.plotPreviewTitle = p.label || '图表预览';
      this.plotPreviewSrc = src;
      this.plotPreviewVisible = true;
    },
    revokePlotBlobUrls() {
      const m = this.plotBlobSrc || {};
      Object.keys(m).forEach((key) => {
        const u = m[key];
        if (u && String(u).startsWith('blob:')) {
          try {
            URL.revokeObjectURL(u);
          } catch (e) { /* ignore */ }
        }
      });
      this.plotBlobSrc = {};
      this.plotBlobTried = {};
      this.plotFailedByFile = {};
    },
    onResultDialogClosed() {
      this.revokePlotBlobUrls();
      this.sheetData = [];
      this.analysisPlots = [];
      this.resultOutputPath = '';
      this.resultViewTab = 'sheet';
      this.currentViewTask = null;
      this.plotPreviewVisible = false;
      this.plotPreviewSrc = '';
      this.plotPreviewTitle = '';
    },
    handleViewer(row) {
      this._plotCacheBust = Date.now();
      const csv = this.extractFeatureResultCsv(row.result);
      if (csv) {
        this.parseAndShowCsvData(csv, row.name, row);
        return;
      }
      this.analysisPlots = [];
      this.resultOutputPath = '';
      this.fetchAndShowResult(row);
    },

    parseAndShowCsvData(csvData, taskName, taskInfo = null) {
      this.revokePlotBlobUrls();
      this.sheetData = [];
      this.currentViewTask = taskInfo; // 保存当前任务信息
      if (taskInfo && taskInfo.result != null) {
        const m = this.extractFeatureResultMeta(taskInfo.result);
        this.resultOutputPath = m.path || '';
        this.analysisPlots = m.plotFiles || [];
      } else {
        this.resultOutputPath = '';
        this.analysisPlots = [];
      }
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
      getTaskById({id: row.id}).then(response => {
        if (response.code === 200 && response.data.result) {
          let raw = response.data.result;
          if (typeof raw === 'string') {
            try {
              raw = JSON.parse(raw);
            } catch (e) {
              raw = null;
            }
          }
          const csv = this.extractFeatureResultCsv(raw);
          if (csv) {
            this._plotCacheBust = Date.now();
            this.parseAndShowCsvData(csv, row.name, { result: raw });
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
      const csv = this.extractFeatureResultCsv(row.result);
      if (csv) {
        this.downloadCsvData(csv, row.name);
        return;
      }
      getTaskById({id: row.id}).then(response => {
        if (response.code === 200 && response.data.result) {
          let raw = response.data.result;
          if (typeof raw === 'string') {
            try {
              raw = JSON.parse(raw);
            } catch (e) {
              raw = null;
            }
          }
          const csv2 = this.extractFeatureResultCsv(raw);
          if (csv2) {
            this.downloadCsvData(csv2, row.name);
          } else {
            this.$message.warning('暂无结果数据可下载');
          }
        } else {
          this.$message.error('获取下载数据失败');
        }
      }).catch(err => {
        this.$message.error('获取下载数据失败: ' + err.message);
      });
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
      this.$nextTick(() => {
        setTimeout(() => this.scheduleFeatureTableLayout(), 80)
        setTimeout(() => this.scheduleFeatureTableLayout(), 320)
      })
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

/* 外圈圆角由容器承担，表格外框避免重复，减少与 fixed 列计算冲突 */
.feature-view-shell ::v-deep .feature-analysis-table.el-table {
  border: none;
  box-shadow: none;
}

/* 勿对 fixed 列单独 display:flex；line-height 与全局 .el-table .cell 一致，避免左列与主表行高计算分叉 */
.feature-view-shell ::v-deep .feature-analysis-table .el-table-column--selection .cell,
.feature-view-shell ::v-deep .feature-analysis-table .el-table-column--expand .cell {
  text-align: center;
  line-height: 1.55;
  padding-left: 6px;
  padding-right: 6px;
}

.feature-view-pager {
  flex-shrink: 0;
  margin-top: 8px;
}

.feature-result-toolbar {
  margin-bottom: 12px;
}

.feature-result-tabs ::v-deep .el-tabs__content {
  min-height: 52vh;
}

.feature-result-sheet {
  height: 62vh;
}

.feature-result-empty {
  text-align: center;
  padding: 48px 16px;
  color: #9ee5e8;
  opacity: 0.85;
}

.feature-result-plots {
  max-height: 65vh;
  overflow-y: auto;
  padding-right: 6px;
}

.feature-result-plots--grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px 16px;
  align-items: start;
}

@media (max-width: 820px) {
  .feature-result-plots--grid {
    grid-template-columns: 1fr;
  }
}

.feature-result-plot-block {
  margin-bottom: 0;
  border: 1px solid rgba(0, 255, 194, 0.12);
  border-radius: 8px;
  padding: 12px;
  background: rgba(12, 24, 36, 0.5);
  min-width: 0;
}

.feature-result-plot-title {
  font-size: 14px;
  font-weight: 600;
  color: #eceff1;
  margin-bottom: 10px;
}

/* 不设 max-height，避免「宽图 + 限高」下浏览器/object-fit 把热力图裁成只见下半截；靠外层滚动看全图 */
.feature-result-plot-img-wrap {
  width: 100%;
  min-height: 120px;
  background: #0a141d;
  border-radius: 4px;
  overflow: hidden;
}

.feature-result-plot-img-wrap--clickable {
  cursor: zoom-in;
}

.feature-result-plot-img {
  width: 100%;
  height: auto;
  max-height: none;
  display: block;
  object-fit: scale-down;
  vertical-align: top;
}

.feature-plot-preview-body {
  max-height: 85vh;
  overflow: auto;
  text-align: center;
  background: #0a141d;
  border-radius: 6px;
  padding: 8px;
}

.feature-plot-preview-img {
  max-width: 100%;
  height: auto;
  display: inline-block;
  vertical-align: top;
}

.feature-result-plot-error {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 160px;
  padding: 16px;
  color: #9ee5e8;
  font-size: 13px;
  text-align: center;
}

/* 展开行与数据行同一表体时，保证展开区底色与表体一致（避免嵌 WebView 里透出底图） */
.feature-view-shell ::v-deep .feature-analysis-table .el-table__expanded-cell {
  background-color: $shell-bg-card !important;
}
</style>

<!-- Slicer 内嵌 WebView：与数据页一致放大字号（html 属性由 mounted 设置） -->
<style lang="scss">
@import "~@/assets/styles/variables.scss";

html[data-slicer-ui="true"] .feature-view-shell {
  font-size: 16px;
}

html[data-slicer-ui="true"] .feature-view-shell .el-table {
  font-size: 15px;
}

html[data-slicer-ui="true"] .feature-view-shell .el-table th > .cell,
html[data-slicer-ui="true"] .feature-view-shell .el-table td > .cell {
  font-size: 15px !important;
  line-height: 1.5 !important;
}

html[data-slicer-ui="true"] .feature-view-shell .el-button {
  font-size: 15px !important;
}

html[data-slicer-ui="true"] .feature-view-shell .feature-view-pager,
html[data-slicer-ui="true"] .feature-view-shell .el-pagination {
  font-size: 15px !important;
}

html[data-slicer-ui="true"] .feature-view-shell .el-timeline-item__content,
html[data-slicer-ui="true"] .feature-view-shell .el-timeline-item__timestamp {
  font-size: 14px !important;
}

html[data-slicer-ui="true"] .feature-view-shell .el-dialog__title,
html[data-slicer-ui="true"] .feature-view-shell .el-form-item__label {
  font-size: 15px !important;
}

html[data-slicer-ui="true"] .echolink-shell-dialog .el-dialog__title,
html[data-slicer-ui="true"] .echolink-shell-dialog .el-form-item__label,
html[data-slicer-ui="true"] .echolink-shell-dialog .el-button {
  font-size: 15px !important;
}

html[data-slicer-ui="true"] .echolink-shell-dialog .el-input__inner {
  font-size: 15px !important;
}
</style>

<!-- append-to-body 弹窗不在 .feature-view-shell 内，需全局类名配色 -->
<style lang="scss">
@import "~@/assets/styles/variables.scss";

.echolink-shell-dialog.el-dialog {
  background-color: $shell-bg-elevated;
  border: 1px solid $shell-cyan-glow-border;
  border-radius: 10px;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.5);
}

.echolink-shell-dialog .el-dialog__header {
  padding: 16px 20px;
  border-bottom: 1px solid $shell-line-muted;
}

.echolink-shell-dialog .el-dialog__title {
  color: $shell-text-title;
  font-weight: 600;
}

.echolink-shell-dialog .el-dialog__headerbtn .el-dialog__close {
  color: $shell-text-secondary;
}

.echolink-shell-dialog .el-dialog__headerbtn .el-dialog__close:hover {
  color: $shell-accent-bright;
}

.echolink-shell-dialog .el-dialog__body {
  background-color: $shell-bg-card;
  color: $shell-text-primary;
  padding: 20px 22px;
}

.echolink-shell-dialog .el-form-item__label {
  color: $shell-text-secondary;
}

.echolink-shell-dialog .el-input__inner,
.echolink-shell-dialog .el-textarea__inner,
.echolink-shell-dialog .el-select .el-input__inner {
  background-color: $shell-bg-elevated;
  border-color: $shell-input-border;
  color: $shell-text-primary;
}

.echolink-shell-dialog .el-input__inner::placeholder,
.echolink-shell-dialog .el-textarea__inner::placeholder {
  color: rgba(158, 229, 232, 0.45);
}

.echolink-shell-dialog .el-button--primary {
  background-color: $shell-accent;
  border-color: $shell-accent;
  color: #061018;
}

.echolink-shell-dialog .el-button--primary:hover,
.echolink-shell-dialog .el-button--primary:focus {
  background-color: $shell-accent-bright;
  border-color: $shell-accent-bright;
  color: #061018;
}

.echolink-shell-dialog .echolink-dialog-hint {
  margin-left: 10px;
  color: $shell-text-secondary;
}

.echolink-shell-dialog--wide .el-dialog__body {
  max-height: calc(100vh - 120px);
  overflow-y: auto;
}

.echolink-shell-dialog .el-tabs__item {
  color: #9ee5e8;
}

.echolink-shell-dialog .el-tabs__item.is-active {
  color: #1cfeff;
}

.echolink-shell-dialog .el-tabs__active-bar {
  background-color: #18c2c3;
}

.echolink-shell-dialog .el-tabs__nav-wrap::after {
  background-color: rgba(100, 210, 215, 0.14);
}
</style>
