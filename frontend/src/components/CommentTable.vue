<script setup>
import { computed, ref } from 'vue'
import { useStore } from '../store'
import CommentNode from './CommentNode.vue'

const store = useStore()
const emit = defineEmits(['open-attachment'])

const sortField = ref('created_at')
const sortAsc = ref(false)

const orderingValue = computed(() => (sortAsc.value ? '' : '-') + sortField.value)

function setSort(field) {
  if (sortField.value === field) {
    sortAsc.value = !sortAsc.value
  } else {
    sortField.value = field
    sortAsc.value = field !== 'created_at'
  }
  store.load(1, orderingValue.value)
}

const pages = computed(() => Math.max(1, Math.ceil(store.count / 25)))
function go(p) {
  if (p < 1 || p > pages.value) return
  store.load(p, orderingValue.value)
}

function arrow(field) {
  if (sortField.value !== field) return ''
  return sortAsc.value ? '▲' : '▼'
}
</script>

<template>
  <div>
    <h3>Top comments ({{ store.count }})</h3>
    <table class="table">
      <thead>
        <tr>
          <th @click="setSort('author__user_name')">User Name <span class="arrow">{{ arrow('author__user_name') }}</span></th>
          <th @click="setSort('author__email')">E-mail <span class="arrow">{{ arrow('author__email') }}</span></th>
          <th @click="setSort('created_at')">Date <span class="arrow">{{ arrow('created_at') }}</span></th>
        </tr>
      </thead>
      <tbody>
        <tr v-if="store.loading"><td colspan="3">Loading…</td></tr>
        <tr v-else-if="!store.items.length"><td colspan="3">No comments yet.</td></tr>
        <template v-else v-for="c in store.items" :key="c.id">
          <tr>
            <td>{{ c.author.user_name }}</td>
            <td>{{ c.author.email }}</td>
            <td>{{ new Date(c.created_at).toLocaleString() }}</td>
          </tr>
          <tr>
            <td colspan="3">
              <CommentNode :comment="c" @open-attachment="$emit('open-attachment', $event)" />
            </td>
          </tr>
        </template>
      </tbody>
    </table>
    <div class="pager" v-if="pages > 1">
      <button :disabled="store.page === 1" @click="go(store.page - 1)">‹</button>
      <button v-for="p in pages" :key="p" :class="{ active: p === store.page }" @click="go(p)">{{ p }}</button>
      <button :disabled="store.page === pages" @click="go(store.page + 1)">›</button>
    </div>
  </div>
</template>
