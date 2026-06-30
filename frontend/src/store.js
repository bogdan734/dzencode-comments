import { defineStore } from 'pinia'
import { fetchComments, fetchReplies } from './api'

export const useStore = defineStore('comments', {
  state: () => ({
    items: [],
    count: 0,
    page: 1,
    ordering: '-created_at',
    repliesById: {},
    loading: false,
  }),
  actions: {
    async load(page = this.page, ordering = this.ordering) {
      this.loading = true
      try {
        const data = await fetchComments(ordering, page)
        this.items = data.results
        this.count = data.count
        this.page = page
        this.ordering = ordering
      } finally {
        this.loading = false
      }
    },
    async loadReplies(id) {
      const data = await fetchReplies(id)
      this.repliesById[id] = data.results || data
    },
    prepend(comment) {
      if (this.ordering === '-created_at' && this.page === 1 && comment.parent === null) {
        this.items.unshift(comment)
      }
      if (comment.parent !== null && this.repliesById[comment.parent]) {
        this.repliesById[comment.parent].push(comment)
      }
    },
  },
})
