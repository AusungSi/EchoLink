<template>
  <div>
    <div :style="{ backgroundColor: color }" class="color-block"></div>
    <p class="label">{{ label }}</p>
  </div>
</template>

<script>
export default {
  props: {
    color: {
      type: String,
      required: true
    },
    label: {
      type: String,
      required: true
    }
  }
};
</script>

<style>
.color-block {
  width: 100px;
  height: 100px;
}

.label {
  margin-top: 10px;
}
</style>
