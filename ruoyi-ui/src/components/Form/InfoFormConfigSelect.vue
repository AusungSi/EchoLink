<script>
import TagSelector from "@/views/connection/TagSelector.vue";
import ClassSelector from "@/components/DataSet/ClassSelector.vue";
import DataSetSelector from "@/components/DataSet/DataSetSelector.vue";
import PatientForm from "@/views/patient/PatientForm.vue";
import draggable from "vuedraggable";
import {isNotNull} from "@/api/tool/data";
import * as XLSX from "xlsx";
import Vue from "vue";
import {addFormConfig, deleteFormConfig, listFormConfig, updateFormConfig} from "@/api/form/formConfig";
import {addPatientBatch} from "@/api/patient/patient";

export default {
  name: "InfoFormConfigSelect",
  components: {PatientForm, draggable, ClassSelector, DataSetSelector, TagSelector},
  props:{
    selectConfig:Object
  },
  data() {
    return {
      selectClass: {id: undefined},
      loading: false,
      addingOption: false,
      editConfigIndex: undefined,
      configOptions: [],
      openTypeDialog: false,
      select: false,
      optionName: undefined,
      editOptions: {},
      addOption: false,
      selectFile: undefined,
      editIndex: undefined,
      creatingItem: undefined,
      fileList: [],
      formConfigLoading: true,
      checkItem: undefined,
      selectTagObjects: [],
      formConfigInfo: {
        type: 'select',
        name: undefined,
        options: []
      },
      sheetData: undefined,
      uploadForm: {
        id: undefined,
        configName: undefined,
        formConfig: [],
      },
      imageType: undefined,
      selectDataSet: {},
      genByDataMode: false,
      previewFormMode: false,
      tableFormOptions: [
        {
          value: "name",
          label: "编号"
        },
        {
          value: "pathologyNumber",
          label: "姓名"
        }
      ],
      tableFormMapper: {
        name: undefined,
        pathologyNumber: undefined,
      },
      editing: false,
      rules: {
        file: [
          {
            validator: (rule, value, callback) => {
              if (!isNotNull(this.selectFile)) {
                callback(new Error("请选择文件"));
              } else {
                callback();
              }
            }, trigger: 'blur'
          }
        ],
        config: [
          {
            validator: (rule, value, callback) => {
              if (!isNotNull(this.selectConfig.id)) {
                callback(new Error("请选择配置"));
              } else {
                callback();
              }
            }, trigger: 'blur'
          }
        ],
        checkItem: [
          {
            validator: (rule, value, callback) => {
              if (!isNotNull(this.checkItem)) {
                callback(new Error("请输入检查项目"));
              } else {
                callback();
              }
            }, trigger: 'blur'
          }
        ]
      }

    }
  },
  mounted() {
    this.getFormConfigs()
  },
  methods: {
    handleRemove(file, fileList) {
      this.selectFile = undefined
    },
    onUpload(response, file) {

    },
    handleChange(file, fileList) {
      this.selectFile = file

    },
    flushForm() {
      this.readFile(this.selectFile.raw, (sheetData) => {
        this.sheetData = sheetData
        this.analysisDataToFrom(sheetData)
      })
    },
    analysisDataToFrom(sheetData) {
      if (sheetData.length === 0) return
      let headers = Object.keys(sheetData[0])

      let typeCount = {}
      for (let i = 0; i < headers.length; i++) {
        typeCount[headers[i]] = new Set()
      }
      for (let i = 0; i < sheetData.length && i < 10000; i++) {
        for (let j = 0; j < headers.length; j++) {
          if (sheetData[i][headers[j]]) {
            typeCount[headers[j]].add(sheetData[i][headers[j]])
          }
        }
      }
      const typeThreshold = 15
      let formConfig = []
      for (let i = 0; i < headers.length; i++) {
        let formConfigInfo = {
          type: 'input',
          name: headers[i],
          options: []
        }
        if (typeCount[headers[i]].size < typeThreshold) {
          formConfigInfo.type = 'select'
          let options = []
          for (let value of typeCount[headers[i]].values()) {
            options.push(value)
          }
          formConfigInfo.options = options
        }
        formConfig.push(formConfigInfo)
      }
      this.uploadForm.formConfig = formConfig
      if (headers.includes("姓名"))
        this.tableFormMapper.name = "姓名"
      if (headers.includes("文件夹序号"))
        this.tableFormMapper.pathologyNumber = "文件夹序号"
      if (headers.includes("住院号"))
        this.tableFormMapper.admissionNumber = "住院号"
      if (headers.includes("性别"))
        this.tableFormMapper.sex = "性别"
      if (headers.includes("年龄"))
        this.tableFormMapper.age = "年龄"
    },
    readFile(file, handleFunction) {

      let reader = new FileReader();
      reader.onload = function (e) {
        let data = e.target.result;
        let wb = XLSX.read(data, {type: 'binary'});
        let worksheet = XLSX.utils.sheet_to_json(wb.Sheets[wb.SheetNames[0]])
        if (handleFunction !== undefined) {
          handleFunction(worksheet)
        }
      };
      reader.readAsBinaryString(file);
    },
    selectType(index) {
      this.editIndex = index
      this.openTypeDialog = true
      this.selectClass.id = this.uploadForm.formConfig[index].selectClass
    },
    addNewOption(index) {
      this.editIndex = index + 1
      this.addingOption = true
      this.openTypeDialog = true
      this.uploadForm.formConfig.splice(index + 1, 0, {})
    },
    handleDelete(editIndex, index) {
      this.uploadForm.formConfig[editIndex].options.splice(index, 1)
    },
    handleEdit(optionIndex, model) {
      Vue.set(this.editOptions, optionIndex, model)
    },
    addSelectOption(editIndex) {

      if (this.uploadForm.formConfig[editIndex].options === undefined)
        this.uploadForm.formConfig[editIndex].options = [];
      this.uploadForm.formConfig[editIndex].options.push(this.optionName);
      this.optionName = undefined;
    },
    configOptionsChange(value) {
      if (value === "" || value === undefined)
        this.creatingItem = undefined
      else
        this.creatingItem = {id: undefined, configName: value}
    },
    getFormConfigs() {
      this.formConfigLoading = true
      listFormConfig({type:'infoForm'}).then(response => {
        if (response.code === 200) {
          this.configOptions = response.data
          this.formConfigLoading = false
        }
      })
    },
    saveConfig() {
      let uploadData = {
        type:'infoForm',
        id: this.uploadForm.id,
        configName: this.uploadForm.configName,
        formConfig: JSON.stringify({data: this.uploadForm.formConfig, mapper: this.tableFormMapper}),
      }
      this.formConfigLoading = true
      updateFormConfig(uploadData).then(response => {
        this.getFormConfigs()
      })
    },
    createConfig() {
      let uploadData = {
        type:'infoForm',
        configName: this.creatingItem.configName,
        formConfig: JSON.stringify({data: this.uploadForm.formConfig, mapper: this.tableFormMapper}),
      }
      this.formConfigLoading = true
      addFormConfig(uploadData).then(response => {
        this.getFormConfigs()
      })
      this.creatingItem = undefined
    },
    changeShowConfig(config) {
      this.uploadForm.configName = config.configName
      this.uploadForm.id = config.id
      this.uploadForm.formConfig = JSON.parse(config.formConfig).data
      let mapper = JSON.parse(config.formConfig).mapper
      this.tableFormMapper = mapper === undefined ? {} : mapper
    },
    deleteConfig(id) {
      deleteFormConfig(id).then(response => {
        this.getFormConfigs()
        if (id === this.selectConfig.id) {
          this.selectConfig.id = undefined
          this.uploadForm.formConfig = undefined
        }
      })
    },
    changeOptionSelect(value) {
      if (value === "" || value === undefined) {
        this.$emit("change",undefined)
        return
      }
      let index = this.configOptions.findIndex((e) => e.id === value)
      if (index === -1) {
        this.$emit("change",undefined)
        return
      }
      this.changeShowConfig(this.configOptions[index])
      this.$emit("change",this.configOptions[index])
    },

    confirmUpload() {
      let valida = false
      this.$refs.mainForm.validate((_valida) => {
        valida = _valida
      })
      if (!valida)
        return
      this.loading = true
      window.onbeforeunload = function (e) {
        e.preventDefault()
        window.onbeforeunload = null
      }

      this.readFile(this.selectFile.raw, (sheetData) => {
        this.sheetData = sheetData
        let uploadList = []
        for (let i = 0; i < sheetData.length; i++) {
          let dataCase = {
            patientName: sheetData[i][this.tableFormMapper.name],
            pathologyNumber: sheetData[i][this.tableFormMapper.pathologyNumber],
            checkItem: this.checkItem,
            dataTagList: this.selectTagObjects.map(e => e.id),
            age: parseInt(sheetData[i][this.tableFormMapper.age]),
            admissionNumber: sheetData[i][this.tableFormMapper.admissionNumber],
            sex: sheetData[i][this.tableFormMapper.sex],
            imageType: this.imageType,
            dataSet: this.selectDataSet.id,
            jsonData: {
              configId: this.uploadForm.id,
              formData: undefined
            }
          }
          let form = {}
          for (let j = 0; j < this.uploadForm.formConfig.length; j++) {
            let key = this.uploadForm.formConfig[j].name
            form[key] = sheetData[i][key]
          }
          dataCase.jsonData.formData = form
          dataCase.jsonData = JSON.stringify(dataCase.jsonData)
          uploadList.push(dataCase)

        }
        let maxSize = 100
        this.uploadBatch(uploadList, 0, maxSize, () => {
          window.onbeforeunload = null
          this.loading = false
          this.$message.success("上传完成")
          this.$emit("confirm")
        })
      })
    },
    uploadBatch(data, beg, maxSize, callback) {
      let batchList = []
      for (let i = beg; i < data.length && i - beg < maxSize; i++) {
        batchList.push(data[i])
        if (i - beg === maxSize - 1 || i === data.length - 1) {
          addPatientBatch(batchList).then(response => {
            if (response.code === 200) {
              this.uploadBatch(data, i + 1, maxSize, callback)
            }
          })
          break
        }
      }
      if (callback !== undefined)
        callback()
    }
  }
}
</script>

<template>
  <div id="batchDiv" v-loading="loading">
    <el-form :rules="rules" ref="mainForm" size="mini" :model="{}" :label-position="'left'" label-width="100px">
      <el-form-item v-if="genByDataMode" label="导入文件" prop="file">
        <el-upload
          action=""
          :on-remove="handleRemove"
          :on-success="onUpload"
          :limit="1"
          :file-list="fileList"
          accept=".csv,.xlsx"
          :auto-upload="false"
          :on-change="handleChange">
          <el-button size="small" type="primary">点击上传</el-button>

          <i class="el-icon-upload"></i>
          <div class="el-upload__tip" slot="tip">只能上传csv/xlsx文件</div>
        </el-upload>
        <el-button @click="flushForm" v-if="selectFile!==undefined" size="small" type="primary">生成配置</el-button>

      </el-form-item>
        <el-select
          v-if="editConfigIndex===undefined"
          v-model="selectConfig.id"
          filterable
          allow-create
          remote
          :remote-method="configOptionsChange"
          @change="changeOptionSelect"
          @clear="selectConfig.id=undefined;uploadForm.formConfig=undefined;editIndex=undefined;$emit('change',undefined)"
          default-first-option
          :loading="formConfigLoading"
          clearable
          placeholder="选择或创建表单配置">
          <el-option
            v-for="(item,index) in configOptions"
            :key="index"
            :label="item.configName"
            :value="item.id"
            style="text-align: justify"
          >
            <el-row type="flex" :justify="'space-between'">
              <el-col>
                {{ item.configName }}

              </el-col>
              <el-col style="display: flex;right: 0;justify-content: flex-end;align-items: center;">
                <el-button style="margin-left: 10px;font-size: 12px;width: 20px;height: 20px;padding:0;justify-content: center" @click="editConfigIndex=item.id;changeShowConfig(item);selectConfig.id=item.id;previewFormMode=true" size="mini"
                           circle class="el-icon-edit-outline"/>
                <el-button type="danger" plain style="margin-left: 10px;font-size: 12px;width: 20px;height: 20px;padding:0;justify-content: center" @click="deleteConfig(item.id)" size="mini" circle class="el-icon-delete"/>
              </el-col>
            </el-row>


          </el-option>
          <el-option
            v-if="creatingItem!==undefined"
            :label="creatingItem.configName"
            :value="creatingItem.id"
            style="text-align: justify"
          >
            {{ creatingItem.configName }}
            <el-button @click="createConfig" type="text" size="mini">添加配置</el-button>
          </el-option>
        </el-select>
        <el-input v-if="editConfigIndex!==undefined" v-model="uploadForm.configName">
          <el-button slot="append" @click="saveConfig();editConfigIndex = undefined" size="mini"
                     class="el-icon-check"></el-button>
        </el-input>
      <el-dialog title="表单预览" width="60%" append-to-body :visible.sync="previewFormMode">
        <el-form-item label="导入数据" prop="file">
          <el-upload
            action=""
            :on-remove="handleRemove"
            :on-success="onUpload"
            :limit="1"
            :file-list="fileList"
            accept=".csv,.xlsx"
            :auto-upload="false"
            :on-change="handleChange"
          >
            <el-button size="small" type="primary">点击上传</el-button>

            <i class="el-icon-upload"></i>
            <div class="el-upload__tip" slot="tip">只能上传csv/xlsx文件</div>
          </el-upload>
          <el-button @click="flushForm" v-if="selectFile!==undefined" size="small" type="primary">生成配置</el-button>

        </el-form-item>
        <el-form-item label="表单预览">
          <template slot-scope="scope">
            <template>
              <el-button @click="uploadForm.formConfig=undefined" class="el-icon-delete"/>
              <el-button v-if="!editing&&editConfigIndex!==undefined" @click="editing=true"
                         class="el-icon-edit-outline"/>
              <el-button v-if="editing" @click="editing=false" class="el-icon-check"/>
            </template>
            <el-form size="mini" style="overflow: scroll;overflow-y:auto;overflow-x: auto;height: 20vh"
                     :label-position="'left'" label-width="200px">
              <draggable :disabled="!editing" v-model="uploadForm.formConfig">
                <div v-for="(formConfig,index) in uploadForm.formConfig" :key="index">
                  <el-form-item :label="formConfig.name">
                    <template v-if="editing" slot="label">
                      <div style="display: flex;align-items: center;justify-items: center;">
                        <div v-if="editing"
                             style="width: 10px; height: 50px;padding-right:5px;margin-right:5px;border-radius: 10px;background-color: #9cc4fb;cursor: grab;"></div>
                        <el-input v-if="editing" v-model="formConfig.name"/>
                      </div>

                    </template>
                    <div v-if="formConfig.type==='input'">
                      <el-input/>
                    </div>
                    <div v-if="formConfig.type==='select'">
                      <el-radio v-for="(option,optionIndex) in formConfig.options" :key="optionIndex"
                                style="white-space: pre-wrap;display: inline-block" :label="option"/>
                    </div>
                    <el-button v-if="editing" class="el-icon-edit-outline" @click="selectType(index)"/>
                    <el-button v-if="editing" class="el-icon-plus" @click="addNewOption(index)"/>
                    <el-button v-if="editing" class="el-icon-delete" @click="uploadForm.formConfig.splice(index,1)"/>

                  </el-form-item>
                </div>

              </draggable>


            </el-form>
          </template>


        </el-form-item>
        <el-form-item label="表单映射">
          <el-form style="height: 10vh;overflow: scroll;overflow-y:auto;overflow-x: auto" :inline="true" size="mini"
                   label-width="60px">
            <el-form-item label="索引">
              <el-select v-model="tableFormMapper.pathologyNumber">
                <el-option
                  class="option"
                  v-if="uploadForm.formConfig!==undefined"
                  v-for="(formConfig,index) in uploadForm.formConfig"
                  :value="formConfig.name"
                  :label="formConfig.name"
                >
                </el-option>
              </el-select>
            </el-form-item>
            <el-form-item label="姓名">
              <el-select v-model="tableFormMapper.name">
                <el-option
                  class="option"
                  v-if="uploadForm.formConfig!==undefined"
                  v-for="(formConfig,index) in uploadForm.formConfig"
                  :value="formConfig.name"
                  :label="formConfig.name"
                >
                </el-option>
              </el-select>
            </el-form-item>
            <el-form-item label="年龄">
              <el-select v-model="tableFormMapper.age">
                <el-option
                  class="option"
                  v-if="uploadForm.formConfig!==undefined"
                  v-for="(formConfig,index) in uploadForm.formConfig"
                  :value="formConfig.name"
                  :label="formConfig.name"
                >
                </el-option>
              </el-select>
            </el-form-item>
            <el-form-item label="性别">
              <el-select v-model="tableFormMapper.sex">
                <el-option
                  class="option"
                  v-if="uploadForm.formConfig!==undefined"
                  v-for="(formConfig,index) in uploadForm.formConfig"
                  :value="formConfig.name"
                  :label="formConfig.name"
                >
                </el-option>
              </el-select>
            </el-form-item>

            <el-form-item label="住院号">
              <el-select v-model="tableFormMapper.admissionNumber">
                <el-option
                  class="option"
                  v-if="uploadForm.formConfig!==undefined"
                  v-for="(formConfig,index) in uploadForm.formConfig"
                  :value="formConfig.name"
                  :label="formConfig.name"
                >
                </el-option>
              </el-select>
            </el-form-item>
          </el-form>
        </el-form-item>
      </el-dialog>

    </el-form>


    <el-dialog v-if="editIndex!==undefined" :visible.sync="openTypeDialog" append-to-body>

      <el-form size="mini" label-position="left" label-width="80px">
        <el-form-item label="名称">
          <el-input v-model="uploadForm.formConfig[editIndex].name"/>
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="uploadForm.formConfig[editIndex].type">
            <el-option label="输入框" value="input"/>
            <el-option label="单选框" value="select"/>
          </el-select>
        </el-form-item>
        <el-form-item v-if="uploadForm.formConfig[editIndex].type==='select'" label="选项">
          <div v-for="(option,optionIndex) in uploadForm.formConfig[editIndex].options" :key="optionIndex"
               :value="option">
            <el-radio
              v-model="select"
              :label="option"
              style="width: 50%"
            >
            <span v-if="editOptions[optionIndex]!==true" @click="handleEdit(optionIndex,true)"
                  style="white-space: pre-wrap;display: inline-block">
              {{ option }}
            </span>
              <el-input size="mini" v-if="editOptions[optionIndex]!==undefined&&editOptions[optionIndex]===true"
                        v-model="uploadForm.formConfig[editIndex].options[optionIndex]"/>
              <el-button v-if="!(editOptions[optionIndex]===true)"
                         size="mini"
                         @click="handleDelete(editIndex,optionIndex)"
                         icon="el-icon-delete"
                         circle>
              </el-button>
              <el-button
                v-if="editOptions[optionIndex]===true"
                size="mini"
                @click="handleEdit(optionIndex,false)"
                icon="el-icon-check"
                circle>
              </el-button>
            </el-radio>
          </div>
          <el-input v-model="optionName" placeholder="请输入选项内容" v-if="addOption">
            <el-button slot="append" icon="el-icon-check" @click="addSelectOption(editIndex)">
            </el-button>
          </el-input>
          <el-button v-if="!addOption" @click="addOption=true">添加选项</el-button>
        </el-form-item>
        <el-form-item label="启用标注">
          <el-switch
            v-model="uploadForm.formConfig[editIndex].marked"
          >
          </el-switch>
        </el-form-item>
        <el-form-item v-if="uploadForm.formConfig[editIndex].marked" label="标注任务">
          <ClassSelector :select-class="selectClass"
                         @change="(value)=>{uploadForm.formConfig[editIndex].selectClass = value}"/>
        </el-form-item>
        <el-form-item align="center">
          <el-button size="small" type="info" style=" display: flex;
  align-items: center;
  justify-content: center;" v-if="addingOption">
            取消
          </el-button>
        </el-form-item>

      </el-form>
    </el-dialog>
  </div>

</template>

<style scoped lang="scss">

</style>
