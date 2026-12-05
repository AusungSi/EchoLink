<template>
  <legacy-feature-notice :target="target" :target-tab="targetTab" />
</template>

<script>
import LegacyFeatureNotice from '@/components/Workflow/LegacyFeatureNotice.vue'

export default {
  name: 'LegacyFeatureRedirect',
  components: { LegacyFeatureNotice },
  props: {
    target: { type: String, default: '/feature/extraction' },
    targetTab: { type: String, default: 'extraction' }
  }
}
</script>
