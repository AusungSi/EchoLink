<template>
  <div style="display: flex; flex-wrap: wrap;">
    <div style="display: inline-block;" :key="index" v-for="(tag,index) in selectTagObjects"
         v-if="tag!==undefined">
      <el-tag style="display: inline-block;margin-left: 2px;" closable :disable-transitions="false"
              @close="selectTag(tag,true)">
        {{ tag.name }}
      </el-tag>
    </div>
    <el-popover
      placement="bottom"
      width="200"
      trigger="hover"
    >
      <TagEditor @update="getTagList" @selected="(tag,del)=>{selectTag(tag,del)}"
                 :dataTagObjects="tagList" :selectedData="selectTagObjects" ref="tagEditor"/>
      <el-button slot="reference"
                 style="display: inline-block;margin-left: 2px;height: 28px;width: 47px;line-height: 30px;padding-top: 0;padding-bottom: 0;"
                 size="small" icon="el-icon-plus"></el-button>
    </el-popover>
  </div>

</template>

<script>
import TagEditor from "@/views/connection/TagEditor";
import {listTags} from "@/api/tag/tag";

export default {
  name: "TagSelector",
  components: {TagEditor},
  props:{
    selectTagObjects: Array,
  },
  data() {
    return {
      dataTagObjects: [],
      tagList: []
    }
  },
  mounted() {
    this.getTagList()
  },
  methods: {
    getTagList() {
      listTags().then(response => {
        if (response.code === 200) {
          this.tagList = response.data
        }
      })
    },
    selectTag(tag, del) {
      let index = this.selectTagObjects.findIndex((e) => e.id === tag.id)
      if (del) {
        if (index !== -1) {
          this.selectTagObjects.splice(index, 1)
        }
      } else {
        if (index===-1) {
          this.selectTagObjects.push(tag)
        }
      }

    }

  }
}
</script>

<style scoped>

</style>
