<template>

  <div>
    <el-select
      style="width: 100%"
      v-if="editIndex===undefined"
      v-model="selectClass.id"
      ref="selectRef"
      filterable
      allow-create
      remote
      :remote-method="selectInputChange"
      @change="changeSelect"
      default-first-option
      :loading="loading"
      clearable
      @clear="selectInputChange(undefined)"
      @focus="selectInputChange(selectClass.id===undefined?undefined:selectClass.name)"
      placeholder="选择或创建类别">
      <el-option
        v-for="(item,index) in ClassList"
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
            <el-button @click="editIndex=index;editShow(item);selectClass.id=item.id" size="mini"
                       circle class="el-icon-edit-outline"/>
            <el-button style="right: 0" @click="deleteOption(item.id)" size="mini" circle class="el-icon-delete"/>
          </el-col>
        </el-row>
      </el-option>
      <el-option
        v-if="inputValue!==undefined&&inputValue!==''"
        :label="inputValue"
        :value="undefined"
        style="text-align: justify"
      >
        <el-button @click="createOption({name:inputValue})" type="text" size="mini">{{ inputValue }}添加配置</el-button>
      </el-option>
      <el-dialog :visible.sync="openDialog" append-to-body>
      </el-dialog>
    </el-select>
    <el-input v-if="editIndex!==undefined" v-model="ClassList[editIndex].name">
      <div
        style="height: 28px;display: flex;align-items: center;justify-content: center;text-align: center;"
        slot="append">
        <div style="padding: 0;margin:0;width: 40px;height: 28px;display: flex">
          <el-color-picker  style="width: 20px;height: 20px;padding: 0;margin: 0" size="mini" v-model="ClassList[editIndex].color"
                           show-alpha
                           :predefine="predefineColors"
          ></el-color-picker>

        </div>
        <div style="padding: 1px">
          <el-divider direction="vertical"></el-divider>

        </div>
        <div style="display: flex;justify-content: center;text-align: center;width: 45px">
          <el-button  @click="updateOption(ClassList[editIndex]);editIndex = undefined" size="mini"
                     class="el-icon-check"></el-button>
        </div>

      </div>

    </el-input>
  </div>
</template>

<script>
import {addClass, deleteClass, listClass, updateClass} from "@/api/dataSet/labelClass";

export default {
  name: "ClassSelector",
  props: {
    selectClass: {
      type:Object,
      default:{}
    },
  },
  data() {
    return {
      loading: true,
      ClassList: [],
      creatingItem: undefined,
      openDialog: false,
      editIndex: undefined,
      inputValue: undefined,
      value: "#FF0000",
      predefineColors: [
        '#FF0000',
        '#00FF00',
        '#A020F0',
        '#000000',
        '#FFFF00',
        '#0000FF',
        '#BEBEBE',
        '#FFC0CB',
        '#A52A2A'
      ],
    }
  },
  mounted() {
    this.listOption()
  },
  methods: {
    listOption(name) {
      this.loading = true
      listClass({name: name}).then(response => {
        if (response.code === 200) {
          this.loading = false
          this.ClassList = response.data
        }
      })
    },
    selectInputChange(value) {
      this.inputValue = value
      this.listOption(value)
    },
    changeSelect(value) {
      this.$emit("change", value)
      let index = this.ClassList.findIndex(e=>e.id===this.selectClass.id)
      console.log(this.selectClass)
      if(index!==-1){
        this.selectClass.id  =this.ClassList[index].id
        this.$set(this.selectClass,'name'  ,this.ClassList[index].name)


      }
      if (value === undefined) {
        //this.createOption({name:this.inputValue})
      }
    },
    createOption(item) {
      this.loading = true
      addClass(item).then(response => {
        this.loading = false
        this.listOption(this.inputValue)
        if (response.code === 200) {
          this.$modal.msgSuccess("创建成功");
        }
      })
    },
    deleteOption(id) {
      this.$confirm('此操作将永久删除此类别, 是否继续?', '提示', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(() => {
        this.loading = true
        if (id === this.selectClass.id)
          this.selectClass.id = undefined
        deleteClass({id: id}).then(response => {
          this.loading = false
          this.listOption(this.inputValue)
          if (response.code === 200) {
            this.$modal.msgSuccess("删除成功");
            if (id === this.selectClass.id)
              this.selectClass.id = undefined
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
      updateClass(item).then(response => {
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
#mark_color {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  height: 100%;
  padding: 0 10px 0 10px;
}
</style>
