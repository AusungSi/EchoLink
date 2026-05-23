<script>
import {getOrDefault} from "@/api/tool/data";

export default {
  name: "FileButton",
  props: {
    type: {
      default: 'folder',
      validator: function (value) {
        return ['folder', 'file', 'csv', 'dataset', 'image'].indexOf(value) !== -1
      }
    },
    fileName: {
      type: String,
      required: true
    },
    src: String,
    file: Object
  },
  data() {
    return {
      typeClass: {
        'folder': {className: 'el-icon-wenjianjia', color: '#00afff'},
        'dataset': {className: 'el-icon-integral', color: '#258ad3'},
        'file': {className: 'el-icon-wenjian1', color: '#67c15f'},
        'image': {},
        'csv': {}
      }
    }
  },
  mounted() {
  },
  methods: {
    getOrDefault,
    click() {
      this.$emit('click')
    }
  }
}
</script>

<template>
  <el-popover
    placement="top-start"
    :title="fileName"
    style="max-width: 300px"
    trigger="hover"
  >
    <div slot="reference" @click="click" class="file-preview">
      <div class="file-icon">
        <el-image v-if="src!==undefined" :src="src"></el-image>
        <i v-if="src===undefined&&typeClass[type].color!==undefined" :style="{color: typeClass[type].color}"
           :class="typeClass[type].className"></i>
        <i v-if="src===undefined&&typeClass[type].color===undefined" :style="{color: typeClass[type].color}"
           :class="typeClass[type].className"></i>
      </div>
      <div class="file-details">
        <div class="file-name">{{ fileName }}</div>
      </div>
    </div>
    <div v-if="file.size!==undefined">
      文件大小：{{ getOrDefault(file.size, 0).toFixed(2) }}MB
    </div>
  </el-popover>

</template>

<style scoped lang="scss">
.file-preview {
  display: inline-block;
  padding: 10px;
  border: none;
  cursor: pointer;
  align-items: center;
  justify-content: center;
  width: 100px;
  height: 100px;
  overflow: hidden;
  text-overflow: ellipsis;

}

.file-preview:hover {
  background-color: #e6f3ff;
  align-items: center;
  justify-content: center;
}


.file-icon {
  justify-content: center;
  align-items: center;
  text-align: center;
}

.file-icon i {
  font-size: 50px;
  align-items: center;
  justify-content: center;
}

.file-details {
  overflow: hidden;
  text-overflow: ellipsis;

}

.file-name {
  padding-top: 5px;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  text-overflow: ellipsis;
  text-align: center;
  font-size: 14px;
}

</style>
