<script setup>
import { onMounted, onUnmounted, ref } from 'vue'
import { useStore } from './store'
import { wsUrl } from './api'
import CommentTable from './components/CommentTable.vue'
import CommentForm from './components/CommentForm.vue'
import Lightbox from './components/Lightbox.vue'

const store = useStore()
const lightbox = ref(null)
let ws = null

onMounted(() => {
  store.load()
  ws = new WebSocket(wsUrl())
  ws.onmessage = (ev) => {
    try {
      const msg = JSON.parse(ev.data)
      if (msg.type === 'comment.created' && msg.comment) {
        store.prepend(msg.comment)
      }
    } catch {}
  }
})
onUnmounted(() => { ws && ws.close() })

function openLightbox(att) { lightbox.value = att }
function closeLightbox() { lightbox.value = null }
</script>

<template>
  <div class="wrap">
    <h1>Comments</h1>
    <div class="panel">
      <h3>Leave a comment</h3>
      <CommentForm />
    </div>
    <div class="panel">
      <CommentTable @open-attachment="openLightbox" />
    </div>
    <Lightbox v-if="lightbox" :attachment="lightbox" @close="closeLightbox" />
  </div>
</template>
