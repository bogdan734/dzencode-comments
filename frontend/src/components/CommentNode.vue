<script setup>
import { ref } from 'vue'
import { useStore } from '../store'
import CommentForm from './CommentForm.vue'

const props = defineProps({ comment: Object })
const emit = defineEmits(['open-attachment'])
const store = useStore()
const replyOpen = ref(false)
const repliesOpen = ref(false)

async function toggleReplies() {
  if (!store.repliesById[props.comment.id]) {
    await store.loadReplies(props.comment.id)
  }
  repliesOpen.value = !repliesOpen.value
}
</script>

<template>
  <div class="comment">
    <div class="comment-head">
      <span class="name">{{ comment.author.user_name }}</span>
      <span class="date">{{ new Date(comment.created_at).toLocaleString() }}</span>
      <a v-if="comment.author.home_page" :href="comment.author.home_page" target="_blank" rel="noopener">site</a>
    </div>
    <div class="comment-body" v-html="comment.text_safe"></div>
    <div v-if="comment.attachments?.length" class="attachments">
      <template v-for="a in comment.attachments" :key="a.id">
        <img v-if="a.kind === 'image'" :src="a.url" :alt="a.original_name" class="thumb"
             @click="$emit('open-attachment', a)" />
        <a v-else href="#" @click.prevent="$emit('open-attachment', a)">📄 {{ a.original_name }}</a>
      </template>
    </div>
    <div style="margin-top: 6px;">
      <button class="btn secondary" @click="replyOpen = !replyOpen">{{ replyOpen ? 'Cancel' : 'Reply' }}</button>
      <button v-if="comment.reply_count" class="btn secondary" @click="toggleReplies">
        {{ repliesOpen ? 'Hide' : 'Show' }} {{ comment.reply_count }} reply(ies)
      </button>
    </div>
    <div v-if="replyOpen" style="margin-top: 8px;">
      <CommentForm :parent-id="comment.id" @posted="replyOpen = false; toggleReplies()" />
    </div>
    <div v-if="repliesOpen && store.repliesById[comment.id]" class="comment-children">
      <CommentNode v-for="child in store.repliesById[comment.id]" :key="child.id"
                   :comment="child" @open-attachment="$emit('open-attachment', $event)" />
    </div>
  </div>
</template>
