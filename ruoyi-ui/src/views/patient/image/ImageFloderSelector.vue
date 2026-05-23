<template>
  <div class="upload_demo">
    <div class="table_info">
      <div>
        <el-button @click="clearList">清空列表</el-button>

        <el-button
          @click="uploadFile('folder')"
          :disabled="tableData.length >= 10000"
        >上传文件夹</el-button
        >
      </div>
      <div class="info">
        <span>{{ tableData.length }}/ 100文件</span>
        <span>大小 {{ handleStorage(totalSize) }}</span>
      </div>
    </div>

    <div
      ref="drag"
      draggable="true"
      class="drag tableBox"
      @dragover="dragover"
      :class="{ drag_border: tableData.length }"
      @drop="onDrop"
    >
      <div class="el-upload__text" v-show="!tableData.length">
        <i class="el-icon-upload" style="margin-right: 6px"></i
        >拖拽文件夹到此处或者
        <el-button type="text" @click="uploadFile('folder')" >添加文件</el-button>
      </div>
      <div v-show="!tableData.length" class="el-upload__text">
        文件上传数量不能超过100个，总大小不超过5GB
      </div>
      <el-table
        :data="tableData"
        v-show="tableData.length"
        class="table_Height"
        stripe
        height="240px"
      >
        <el-table-column prop="name" label="名称">
          <template v-slot="{ row }">
            <span v-if="row.isFolder" style="margin-right: 6px">
              <i class="el-icon-folder-opened"></i>
            </span>
            <span v-else style="margin-right: 6px">
              <i class="el-icon-document"></i>
            </span>
            <span>{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column  v-if="classOptions!==undefined" size="mini" label="类别" width="200px">
          <template v-slot="{ row }">
            <el-select v-model="row.classId">
              <el-option v-for="(item,index) in classOptions" :key="index" :label="item.name" :value="item.id">

              </el-option>
            </el-select>
          </template>
        </el-table-column>
        <el-table-column prop="size" label="文件大小" width="200px">
          <template v-slot="{ row }">
            {{ handleStorage(row.size) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100px">
          <template v-slot="{ row, $index }">
            <el-button
              type="text"
              :disabled="!!row.loaded"
              @click.stop="deleteFile(row, $index)"
            >删除</el-button
            >
          </template>
        </el-table-column>
      </el-table>
    </div>
    <!-- 文件读取中不能上传，文件上传数量不能超过100，总大小不能超过 5 GB -->
    <div class="flex_center" style="margin-top: 20px">
      <el-button
        type="primary"
        :loading="loading"
        :disabled="
          loading ||
          tableData.length > 100 ||
          totalSize > 50 * 1024 * 1024 * 1024
        "
        @click="uploadFileList"
      >{{ loading ? "文件读取中" : "解析内容" }}</el-button>
    </div>
    <!-- 上传文件 -->
    <input type="file" ref="file" hidden multiple @change="uploadeFile" />

    <!-- 上传文件夹-->
    <input
      type="file"
      ref="folder"
      hidden
      @change="folderChange"
      multiple
      webkitdirectory
    />
  </div>
</template>
<script>
export default {
  name:"ImageFolderSelector",
  props:{
    classOptions:Array
  },
  data() {
    return {
      tableData: [],
      uploading: false,
      time: 0,
      loading: false,
    };
  },

  computed: {
    totalSize() {
      let total = 0;
      this.tableData.forEach((item) => {
        total += item.size;
      });
      return total;
    },
  },

  methods: {
    addFiles() {
      this.$nextTick(() => {
        this.$refs["file"].click();
      });
    },

    dragover(e) {
      e.preventDefault();
    },

    onDrop(e) {
      e.preventDefault();
      const dataTransfer = e.dataTransfer;
      if (
        dataTransfer.items &&
        dataTransfer.items[0] &&
        dataTransfer.items[0].webkitGetAsEntry
      ) {
        this.webkitReadDataTransfer(dataTransfer, e);
      }
    },

    // 拖拽文件处理
    webkitReadDataTransfer(dataTransfer) {
      let fileNum = dataTransfer.items.length;
      let files = [];
      this.loading = true;

      // 递减计数，当fileNum为0，说明读取文件完毕
      const decrement = () => {
        if (--fileNum === 0) {
          this.handleFiles(files);
          this.loading = false;
        }
      };

      // 递归读取文件方法
      const readDirectory = (reader) => {
        // readEntries() 方法用于检索正在读取的目录中的目录条目，并将它们以数组的形式传递给提供的回调函数。
        reader.readEntries((entries) => {
          if (entries.length) {
            fileNum += entries.length;
            entries.forEach((entry) => {
              if (entry.isFile) {
                entry.file((file) => {
                  readFiles(file, entry.fullPath);
                }, readError);
              } else if (entry.isDirectory) {
                readDirectory(entry.createReader());
              }
            });

            readDirectory(reader);
          } else {
            decrement();
          }
        }, readError);
      };
      // 文件对象
      const items = dataTransfer.items;
      // 拖拽文件遍历读取
      for (var i = 0; i < items.length; i++) {
        var entry = items[i].webkitGetAsEntry();
        if (!entry) {
          decrement();
          return;
        }

        if (entry.isFile) {
          readFiles(items[i].getAsFile(), entry.fullPath, "file");
        } else {
          // entry.createReader() 读取目录。
          readDirectory(entry.createReader());
        }
      }

      function readFiles(file, fullPath) {
        file.fullPath =fullPath
        file.relativePath = fullPath.substring(1);
        files.push(file);
        decrement();
      }
      function readError(fileError) {
        throw fileError;
      }
    },

    handleFiles(files) {
      // 按文件名称去存储列表，考虑到批量拖拽不会有同名文件出现
      const dirObj = {};
      files.forEach((item) => {
        // relativePath 和 name 一致表示上传的为文件，不一致为文件夹
        // 文件直接放入table表格中
        if (item.relativePath === item.name) {
          this.tableData.push({
            name: item.name,
            filesList: [item.file],
            isFolder: false,
            size: item.size,
          });
        }
        // 文件夹，需要处理后放在表格中
        if (item.relativePath !== item.name) {
          const filderName = item.relativePath.split("/")[0];
          if (dirObj[filderName]) {
            // 放入文件夹下的列表内
            let dirList = dirObj[filderName].filesList || [];
            dirList.push(item);
            dirObj[filderName].filesList = dirList;
            // 统计文件大小
            let dirSize = dirObj[filderName].size;
            dirObj[filderName].size = dirSize ? dirSize + item.size : item.size;
          } else {
            dirObj[filderName] = {
              filesList: [item],
              size: item.size,
            };
          }
        }
      });

      // 放入tableData
      Object.keys(dirObj).forEach((key) => {
        this.tableData.push({
          name: key,
          filesList: dirObj[key].filesList,
          isFolder: true,
          size: dirObj[key].size,
        });
      });
    },

    // input选择文件夹只能单选
    folderChange(e) {
      const filesList = e.target.files;
      let size = 0;
      const fileName = filesList[0].webkitRelativePath.split("/")[0];
      Array.from(filesList).forEach((item) => {
        item.relativePath = item.webkitRelativePath;
        size += item.size;
      });

      const fileObj = {
        name: fileName,
        filesList,
        isFolder: true,
        size,
      };

      this.tableData.push(fileObj);
    },

    deleteFile(row, index) {
      // 至于为什么不用filter,而是通过下标删除，需要考虑文件同名同样大小问题。
      // 当然通过index去删除也不是最好办法，最好办法是生成为一hash,可以通过md5去计算。大批量文件md5也比较耗费时间
      this.tableData.splice(index, index + 1);
    },

    uploadFile(ref, e) {
      if (e) e.stopPropagation();
      this.$refs[ref].click();
    },

    // 清空文件
    clearList() {
      this.tableData = [];
    },

    // 选择文档后的处理
    async uploadeFile() {
      try {
        const dom = this.$refs["file"];
        const files = dom.files;
        if (files.length > 200) {
          this.$message.warning("每次最多上传200个文件");
          return;
        }
        Array.from(files).forEach((file) => {
          this.tableData.push({
            name: file.name,
            filesList: [file],
            isFolder: false,
            size: file.size,
          });
        });
        dom.value = "";
      } catch (error) {
        console.log(error);
      }
    },

    // 文件上传,需要注意浏览器不同允许并发的数量也不同大多在4-8个区间 edeg 和 chrome 允许6个同时发送
    async uploadFileList() {this.$emit("confirm",this.tableData)},

    handleStorage(value) {
      let size = "";
      if (value / Math.pow(1024, 3) > 1024) {
        size = (value / Math.pow(1024, 4)).toFixed(2) + " TB";
      } else if (value / Math.pow(1024, 2) > 1024) {
        size = (value / Math.pow(1024, 3)).toFixed(2) + " GB";
      } else if (value / 1024 > 1024) {
        size = (value / Math.pow(1024, 2)).toFixed(2) + " MB";
      } else if (value > 1024) {
        size = (value / 1024).toFixed(2) + " KB";
      } else {
        size = value + " B";
      }
      return size;
    },
  },
};
</script>

<style lang="scss" scoped>
.upload_demo {
  width: 100%;
}

.flex_center {
  display: flex;
  align-items: center;
  justify-content: center;
}

.el-upload__text {
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  line-height: 20px;
  text-align: center;
  color: #999999;
}

.table_info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  .info {
    font-size: 12px;
    color: #999999;
    & span:first-child {
      margin-right: 10px;
    }
  }
}

.el-icon-upload {
  font-size: 19px;
  margin: 0;
}

.el-upload__text:first-child {
  margin-top: 40px;
}

.addFiles {
  color: #337dff;
}

.drag {
  width: 100%;
  height: 240px;
  margin-top: 10px;
  border: 2px dashed #edeff3;
}

.tableBox {
  height: 100%;
  min-height: 240px;
}

.drag_border {
  border: 2px dashed #dfe1e5;
}

.el-upload__text:first-child {
  margin-top: 80px;
}
</style>
