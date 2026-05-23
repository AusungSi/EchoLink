<template>

  <div>
    <el-card>
      <template slot="header">
        <el-page-header @back="handleClickPath(pathRoute.length-2)" v-if="pathRoute.length>1">
          <template>
            <i class="el-icon-arrow-up"></i>
          </template>
          <template slot="content">
        <span v-for="(path,index) in pathRoute">
          <i v-if="index!==0" class="el-breadcrumb__separator el-icon-arrow-right"> </i>
          <span v-if="index!==pathRoute.length-1" @click="handleClickPath(index)"
                style="font-size: 14px;cursor: pointer;font-weight: bold">
          {{ path.name }}
        </span>
           <span v-if="index===pathRoute.length-1" style="font-size: 14px">
          {{ path.name }}
        </span>
        </span>
          </template>
        </el-page-header>
        <el-page-header v-if="pathRoute.length<=1" id="page_header_root">
          <template slot="content">

       <span v-if="pathRoute.length<=1" v-for="(path,index) in pathRoute">
           <span v-if="index===pathRoute.length-1" style="font-size: 14px">
          {{ path.name }}
        </span>
    </span>
          </template>

        </el-page-header>
      </template>
      <FileButton @click="handFileClick(file)" v-for="(file,index) in showPathList" :key="index" :file-name="file.name"
                  :type="file.type" :src="file.src" :file="file"/>
    </el-card>


  </div>


</template>
<script>
import DataSetSelector from "@/components/DataSet/DataSetSelector.vue";
import {listDataSet} from "@/api/dataSet/dataSet";
import FileButton from "@/views/connection/FileButton.vue";
import {getPathInfo} from "@/api/dataSet/fileManage";

export default {
  name: "FileManage",
  components: {FileButton, DataSetSelector},
  data() {
    return {
      loading: false,
      datasetList: [],
      showPathList: [],
      pathRoute: [{path: '/', name: 'root'}]
    }
  },
  watch: {
    pathRoute: function () {


    }
  },
  mounted() {
    this.getDataSetList()
  },
  methods: {
    getDataSetList() {
      this.loading = true
      listDataSet({}).then(response => {
        if (response.code === 200) {
          this.loading = false
          this.datasetList = response.rows
          let pathInfoList = []
          for (let i = 0; i < this.datasetList.length; i++) {
            let oneInfo = {
              path: BigInt(this.datasetList[i].id).toString(16).toUpperCase(),
              name: this.datasetList[i].name,
              type: 'dataset',
              size: undefined
            }
            pathInfoList.push(oneInfo)
          }
          this.showPathList = pathInfoList
        }
      })
    },
    analyzePathListInfo(pathList) {
      let pathInfoList = []
      for (let name in pathList) {
        let normalName = name.replace(/\\/g, '/');

        let fileName = normalName.split("/").pop();
        let lastDotIndex = fileName.lastIndexOf(".");
        let fileType = "folder"
        if (lastDotIndex !== -1 && lastDotIndex < fileName.length - 1) {
          fileType = fileName.slice(lastDotIndex + 1).toLowerCase();
        } else {
          fileType = "folder";
        }
        let src = undefined
        if (fileType === "bmp" || fileType === 'png' || fileType === 'jpg') {
          src = '/python/images/min/' + this.getFullPath() + '/' + name
          fileType = 'image'
        } else if (fileType !== "folder") {
          fileType = "file"
        }

        let oneInfo = {
          src: src,
          path: name,
          name: fileName,
          type: fileType,
          size: pathList[name]
        }
        pathInfoList.push(oneInfo)
      }
      return pathInfoList
    },
    handlePathRoute(path) {
      getPathInfo({'path': path}).then(response => {
        if (response.code === 200) {
          this.showPathList = this.analyzePathListInfo(response.data)
        }
      })
    },
    handleClickPath(index) {
      this.pathRoute.splice(index + 1, this.pathRoute.length - (index + 1))
      if (index === 0) {
        this.getDataSetList()
        return
      }
      this.handlePathRoute(this.getFullPath())
    },
    getFullPath() {
      let fullPath = ""
      for (let i = 1; i < this.pathRoute.length; i++) {
        fullPath += this.pathRoute[i].path + '/'
      }
      return fullPath
    },
    handFileClick(file) {
      if (file.type === 'dataset') {
        this.pathRoute.push({path: file.path, name: file.name})
        getPathInfo({'path': file.path}).then(response => {
          if (response.code === 200) {
            this.showPathList = this.analyzePathListInfo(response.data)
          }
        })
      }
      if (file.type === 'folder') {
        this.pathRoute.push({path: file.path, name: file.name})
        getPathInfo({'path': this.getFullPath()}).then(response => {
          if (response.code === 200) {
            this.showPathList = this.analyzePathListInfo(response.data)
          }
        })
      }
    }
  }
}
</script>

<style scoped>


</style>

<style>
#page_header_root .el-page-header__left {
  display: none;
}

</style>
