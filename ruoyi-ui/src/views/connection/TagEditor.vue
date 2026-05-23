<template>
  <div>
    <div style="display: flex; flex-wrap: wrap;">
      <div style="display: inline-block;" :key="index" v-for="(tag,index) in showTags" v-if="tag!==undefined">
        <el-tag style="display: inline-block;margin-left: 2px;cursor: pointer" closable :disable-transitions="false"
                @click="selectTag(tag)"
                @close="handleClose(tag)">
          {{ tag.name }}
        </el-tag>
      </div>
      <el-button @click="handleCreateTag()"
                 style="display: inline-block;margin-left: 2px;height: 28px;line-height: 30px;padding-top: 0;padding-bottom: 0;"
                 size="small">
        + 创建标签
      </el-button>
    </div>
    <el-dialog :show-close="showClose" :visible.sync="dialogVisible" width="500px" append-to-body>
      <el-form ref="form" :model="tagForm" :rules="rules" label-width="80px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="tagForm.name" placeholder="请输入标签名"/>
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input v-model="tagForm.description" placeholder="请输入标签描述"/>
        </el-form-item>
      </el-form>
      <div slot="footer" class="dialog-footer">
        <el-button type="primary" @click="submitForm">确 定</el-button>
        <el-button @click="cancel">取 消</el-button>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import {addTag, deleteTag, listTags} from "@/api/tag/tag";

export default {
  name: "TagEditor",
  props: {
    selectedData: Array,
    dataTagObjects: Array,

  },
  watch: {
    dataTagObjects: function (newVal, oldVal) {
      this.showTags = []
      for (let i = 0; i < this.dataTagObjects.length; i++) {
        let selected = this.selectedData.find(e => {
          if(e===undefined)return undefined
          return e.id === this.dataTagObjects[i].id
        })
        if (selected === undefined) {
          this.showTags.push(this.dataTagObjects[i])
        }
      }
    },
    selectedData: function (newVal, oldVal) {
      this.showTags = []
      for (let i = 0; i < this.dataTagObjects.length; i++) {
        let selected = this.selectedData.find(e => {
          if(e===undefined)return undefined
          return e.id === this.dataTagObjects[i].id
        })
        if (selected === undefined) {
          this.showTags.push(this.dataTagObjects[i])
        }
      }
    }
  },
  data() {
    return {
      dialogVisible: false,
      showClose: false,
      showTags: [],
      tagForm: {
        name: undefined,
        description: undefined
      },
      rules: {
        name: [
          {required: true, message: "名称不能为空", trigger: "blur"}
        ],
      }
    }
  },
  mounted() {
    this.showTags = []
    for (let i = 0; i < this.dataTagObjects.length; i++) {
      let selected = this.selectedData.find(e => {
        if(e===undefined)return undefined
        return e.id === this.dataTagObjects[i].id
      })

      if (selected === undefined) {
        this.showTags.push(this.dataTagObjects[i])
      }
    }
    // listTags().then(response=>{
    //   if(response.code===200){
    //     this.dataTagObjects = []
    //     for(let i=0;i<response.data.length;i++){
    //       let selected = this.selectedData.find(e=>{
    //         return e.id===response.data[i].id
    //       })
    //       if(!selected){
    //         this.dataTagObjects.push(response.data[i])
    //       }
    //     }
    //
    //   }
    // })
  },
  methods: {
    openTagEditor: function () {
      this.dialogVisible = true
    },
    getTags: function () {
      listTags().then(response => {
        if (response.code === 200) {
          this.dataTagObjects = response.data
          this.showTags = []
          for (let i = 0; i < this.dataTagObjects.length; i++) {
            let selected = this.selectedData.find(e => {
              if(e===undefined)return undefined
              return e.id === this.dataTagObjects[i].id
            })
            if (selected === undefined) {
              this.showTags.push(this.dataTagObjects[i])
            }
          }
        }
      })
    },
    handleCreateTag: function () {
      this.dialogVisible = true
    },
    submitForm: function () {
      addTag(this.tagForm).then(response => {
        if (response.code === 200) {
          this.$emit("update")
          this.getTags()
        }
      })
      this.dialogVisible = false
    },
    cancel: function () {
      this.dialogVisible = false
    },
    selectTag: function (tag) {
      this.$emit("selected", tag)
    },
    handleClose(tag) {
      deleteTag(tag.id).then((response) => {
          if (response.code === 200) {
            this.$modal.msgSuccess("删除成功");
            this.getTags()
          }
        }
      )

    }
  }
}
</script>

<style scoped>

</style>
