<script setup>
import { onMounted, ref } from 'vue'

const props = defineProps({ attachment: Object })
const emit = defineEmits(['close'])
const textContent = ref('')

onMounted(async () => {
  if (props.attachment.kind === 'text') {
    try {
      const r = await fetch(props.attachment.url)
      textContent.value = await r.text()
    } catch (e) {
      textContent.value = 'Failed to load.'
    }
  }
})
</script>

<template>
  <div class="lightbox" @click.self="$emit('close')">
    <img v-if="attachment.kind === 'image'" :src="attachment.url" :alt="attachment.original_name" />
    <pre v-else>{{ textContent }}</pre>
  </div>
</template>
