<script setup>
import { onMounted, ref } from 'vue'
import { createComment, fetchCaptcha, previewText } from '../api'
import { useStore } from '../store'

const props = defineProps({ parentId: { type: Number, default: null } })
const emit = defineEmits(['posted'])
const store = useStore()

const form = ref({
  user_name: '',
  email: '',
  home_page: '',
  text: '',
  captcha_value: '',
})
const captcha = ref({ key: '', image_url: '' })
const image = ref(null)
const textFile = ref(null)
const errors = ref({})
const previewHtml = ref('')
const previewErrors = ref([])
const textareaRef = ref(null)

async function reloadCaptcha() {
  captcha.value = await fetchCaptcha()
}
onMounted(reloadCaptcha)

const NAME_RX = /^[A-Za-z0-9]+$/
const EMAIL_RX = /^[^@\s]+@[^@\s]+\.[^@\s]+$/

function validateClient() {
  const e = {}
  if (!NAME_RX.test(form.value.user_name)) e.user_name = 'Latin letters and digits only.'
  if (!EMAIL_RX.test(form.value.email)) e.email = 'Invalid email.'
  if (form.value.home_page && !/^https?:\/\//i.test(form.value.home_page)) e.home_page = 'Must start with http(s)://'
  if (!form.value.text.trim()) e.text = 'Required.'
  if (!form.value.captcha_value) e.captcha = 'Required.'
  errors.value = e
  return Object.keys(e).length === 0
}

async function doPreview() {
  const r = await previewText(form.value.text)
  previewHtml.value = r.html
  previewErrors.value = r.errors
}

function wrap(tag) {
  const ta = textareaRef.value
  if (!ta) return
  const s = ta.selectionStart, e = ta.selectionEnd
  const before = form.value.text.slice(0, s)
  const sel = form.value.text.slice(s, e)
  const after = form.value.text.slice(e)
  let opening = `<${tag}>`, closing = `</${tag}>`
  if (tag === 'a') { opening = '<a href="" title="">'; closing = '</a>' }
  form.value.text = before + opening + sel + closing + after
}

async function submit() {
  if (!validateClient()) return
  try {
    const payload = {
      user_name: form.value.user_name,
      email: form.value.email,
      home_page: form.value.home_page,
      text: form.value.text,
      captcha_key: captcha.value.key,
      captcha_value: form.value.captcha_value,
    }
    if (props.parentId) payload.parent = props.parentId
    if (image.value) payload.image = image.value
    if (textFile.value) payload.text_file = textFile.value
    await createComment(payload)
    form.value = { user_name: '', email: '', home_page: '', text: '', captcha_value: '' }
    image.value = null; textFile.value = null
    previewHtml.value = ''
    await reloadCaptcha()
    if (!props.parentId) await store.load()
    emit('posted')
  } catch (err) {
    errors.value = err?.response?.data || { _: 'Server error' }
    await reloadCaptcha()
  }
}
</script>

<template>
  <form @submit.prevent="submit">
    <div class="form-row">
      <input v-model="form.user_name" placeholder="User Name" />
      <input v-model="form.email" placeholder="E-mail" />
      <input v-model="form.home_page" placeholder="Home page (optional)" />
    </div>
    <div v-if="errors.user_name" class="error">{{ errors.user_name }}</div>
    <div v-if="errors.email" class="error">{{ errors.email }}</div>
    <div v-if="errors.home_page" class="error">{{ errors.home_page }}</div>

    <div class="tag-bar">
      <button type="button" @click="wrap('i')">[i]</button>
      <button type="button" @click="wrap('strong')">[strong]</button>
      <button type="button" @click="wrap('code')">[code]</button>
      <button type="button" @click="wrap('a')">[a]</button>
    </div>
    <div class="form-row">
      <textarea ref="textareaRef" v-model="form.text" placeholder="Your message…"></textarea>
    </div>
    <div v-if="errors.text" class="error">{{ Array.isArray(errors.text) ? errors.text.join('; ') : errors.text }}</div>

    <div class="form-row">
      <label>Image (JPG/GIF/PNG, auto-resized to 320×240):
        <input type="file" accept="image/jpeg,image/png,image/gif" @change="image = $event.target.files[0]" />
      </label>
      <label>Text file (TXT, ≤100KB):
        <input type="file" accept=".txt,text/plain" @change="textFile = $event.target.files[0]" />
      </label>
    </div>

    <div class="captcha-row">
      <img v-if="captcha.image_url" :src="captcha.image_url" alt="captcha" />
      <button type="button" class="btn secondary" @click="reloadCaptcha">↻</button>
      <input v-model="form.captcha_value" placeholder="CAPTCHA" />
    </div>
    <div v-if="errors.captcha" class="error">{{ errors.captcha }}</div>

    <div style="margin-top: 10px;">
      <button type="button" class="btn secondary" @click="doPreview">Preview</button>
      <button type="submit" class="btn">{{ parentId ? 'Reply' : 'Post' }}</button>
    </div>

    <div v-if="previewHtml" class="panel" style="margin-top: 10px;">
      <strong>Preview:</strong>
      <div v-html="previewHtml"></div>
      <div v-if="previewErrors.length" class="error">{{ previewErrors.join('; ') }}</div>
    </div>
  </form>
</template>
