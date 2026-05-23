<template>

  <div>
    <el-select
      style="width: 100%"
      v-if="editIndex===undefined"
      v-model="selectDataSet.id"
      ref="selectRef"
      filterable
      :allow-create="allowCreate"
      remote
      :remote-method="selectInputChange"
      @change="changeSelect"
      default-first-option
      :loading="loading"
      clearable
      @clear="selectInputChange(undefined)"
      @focus="selectInputChange(selectDataSet.id===undefined?undefined:selectDataSet.name)"
      :placeholder="allowCreate ? '选择或创建数据集' : '选择数据集'">
      <el-option
        v-for="(item,index) in dataSetList"
        :key="index"
        :label="item.name"
        :value="item.id"
        style="text-align: justify"
      >
        <el-row type="flex" :justify="'space-between'">
          <el-col>
            {{ item.name }}
          </el-col>
          <el-col>
            <el-button @click="editIndex=index;editShow(item);selectDataSet.id=item.id" size="mini"
                       circle class="el-icon-edit-outline"/>
            <el-button style="right: 0" @click="deleteOption(item.id)" size="mini" circle class="el-icon-delete"/>
          </el-col>
        </el-row>
      </el-option>
      <el-option
        v-if="inputValue!==undefined&&inputValue!==''&&allowCreate"
        :label="inputValue"
        :value="undefined"
        style="text-align: justify"
      >
        <el-button @click="createOption({name:inputValue})" type="text" size="mini">{{ inputValue }}添加配置</el-button>
      </el-option>
      <el-dialog :visible.sync="openDialog" append-to-body>
      </el-dialog>
    </el-select>
    <el-input v-if="editIndex!==undefined" v-model="dataSetList[editIndex].name">
      <el-button slot="append" @click="updateOption(dataSetList[editIndex]);editIndex = undefined" size="mini"
                 class="el-icon-check"></el-button>
    </el-input>
  </div>
</template>

<script>
import {addDataSet, deleteDataSet, listDataSet, updateDataSet} from "@/api/dataSet/dataSet";

export default {
  name: "DataSetSelector",
  props:{
    selectDataSet: Object,
    allowCreate: {
      type: Boolean,
      default: false
    }
  },
  data() {
    return {
      loading: true,
      dataSetList: [],
      creatingItem: undefined,
      openDialog: false,
      editIndex: undefined,
      inputValue: undefined,
    }
  },
  mounted() {
    this.listOption()
  },
  methods: {
    listOption(name) {
      this.loading = true
      listDataSet({name: name}).then(response => {
        this.loading = false
        if (response.code === 200) {
          // 新的list端点返回AjaxResult，数据在data字段中
          this.dataSetList = response.data || []
          console.log('数据集查询成功:', this.dataSetList)
          
          // 如果没有数据集且没有搜索条件，提示用户
          if (!name && this.dataSetList.length === 0) {
            this.$modal.msgInfo('暂无数据集，请先在数据集管理页面创建数据集')
          }
        } else {
          console.error('数据集查询失败:', response.msg)
          this.$modal.msgError(response.msg || '数据集查询失败')
          this.dataSetList = []
        }
      }).catch(error => {
        this.loading = false
        console.error('数据集查询异常:', error)
        this.$modal.msgError('数据集查询失败，请检查网络连接或权限设置')
        this.dataSetList = []
      })
    },
    selectInputChange(value) {
      this.inputValue = value
      this.listOption(value)
    },
    changeSelect(value) {
      this.$emit("change",value)

      if (value === undefined) {
        //this.createOption({name:this.inputValue})
      }
    },
    createOption(item) {
      // 检查是否允许创建
      if (!this.allowCreate) {
        this.$modal.msgWarning("请先通过数据集管理页面创建数据集");
        return;
      }
      
      // 如果允许创建，但没有必需字段，给出提示
      if (!item.taskConfigId && !item.saveType) {
        this.$modal.msgWarning("创建数据集需要完整信息，请通过数据集管理页面创建");
        return;
      }
      
      this.loading = true
      addDataSet(item).then(response => {
        this.loading = false
        this.listOption(this.inputValue)
        if (response.code === 200) {
          this.$modal.msgSuccess("创建成功");
          this.selectDataSet.id = response.data.id;
          this.selectDataSet.name = response.data.name;
        } else {
          this.$modal.msgError(response.msg || "创建失败");
        }
      }).catch(error => {
        this.loading = false
        this.$modal.msgError("创建失败，请检查网络连接");
      })
    },
    deleteOption(id) {
      this.$confirm('此操作将永久删除此数据集, 是否继续?', '提示', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(() => {
        this.loading = true
        if (id === this.selectDataSet.id)
          this.selectDataSet.id = undefined
        deleteDataSet({id: id}).then(response => {
          this.loading = false
          this.listOption(this.inputValue)
          if (response.code === 200) {
            this.$modal.msgSuccess("删除成功");
            if (id === this.selectDataSet.id)
              this.selectDataSet.id = undefined
          }
        })

      }).catch(() => {
        this.$message({
          type: 'info',
          message: '已取消删除'
        });

      });

    },
    editShow(item) {

    },
    updateOption(item) {
      this.loading = true
      updateDataSet(item).then(response => {
        this.loading = false
        this.listOption(this.inputValue)
        if (response.code === 200) {
          this.$modal.msgSuccess("修改成功");
        }
      })
    }
  }
}
</script>

<style scoped>

</style>
