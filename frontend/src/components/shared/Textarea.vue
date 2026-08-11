<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'

interface Props {
  modelValue?: string
  placeholder?: string
  disabled?: boolean
  rows?: number
  maxlength?: number
  label?: string
  error?: string
}

const props = withDefaults(defineProps<Props>(), {
  placeholder: '',
  disabled: false,
  rows: 3,
  label: '',
  error: ''
})

const emit = defineEmits<{
  'update:modelValue': [value: string]
  focus: [event: FocusEvent]
  blur: [event: FocusEvent]
}>()

const textareaRef = ref<HTMLTextAreaElement>()

function handleInput(e: Event) {
  const target = e.target as HTMLTextAreaElement
  emit('update:modelValue', target.value)
  autoResize()
}

function autoResize() {
  if (textareaRef.value) {
    textareaRef.value.style.height = 'auto'
    textareaRef.value.style.height = Math.min(textareaRef.value.scrollHeight, 400) + 'px'
  }
}

watch(() => props.modelValue, () => {
  nextTick(autoResize)
})
</script>

<template>
  <div class="textarea-wrapper">
    <label v-if="label" class="textarea-label">{{ label }}</label>
    <textarea
      ref="textareaRef"
      :value="modelValue"
      :placeholder="placeholder"
      :disabled="disabled"
      :rows="rows"
      :class="[
        'textarea',
        { 'textarea-disabled': disabled, 'textarea-error': error }
      ]"
      :maxlength="maxlength"
      @input="handleInput"
      @focus="$emit('focus', $event)"
      @blur="$emit('blur', $event)"
    ></textarea>
    <span v-if="maxlength" class="textarea-count">{{ (modelValue || '').length }}/{{ maxlength }}</span>
    <span v-if="error" class="textarea-error-text">{{ error }}</span>
  </div>
</template>

<style scoped>
.textarea-wrapper {
  display: flex;
  flex-direction: column;
}

.textarea-label {
  font-size: var(--font-size-base);
  font-weight: var(--font-weight-medium);
  color: var(--color-text-primary);
  margin-bottom: var(--spacing-sm);
}

.textarea {
  padding: var(--spacing-md) var(--spacing-lg);
  border: var(--border-width-default) solid var(--color-border-default);
  border-radius: var(--radius-lg);
  font-family: var(--font-family-primary);
  font-size: var(--font-size-base);
  color: var(--color-text-primary);
  background: #fff;
  outline: none;
  resize: none;
  transition: border-color var(--transition-fast), box-shadow var(--transition-fast);
  box-sizing: border-box;
  line-height: 1.8;
  min-height: 150px;
}

.textarea:focus {
  border-color: var(--color-border-focus);
  box-shadow: 0 0 0 3px rgba(24, 144, 255, 0.1);
}

.textarea::placeholder {
  color: var(--color-text-placeholder);
}

.textarea-disabled {
  background: #F5F5F5;
  color: var(--color-text-tertiary);
  cursor: not-allowed;
  border-color: var(--color-border-disabled);
}

.textarea-error {
  border-color: var(--color-danger);
}

.textarea-error:focus {
  border-color: var(--color-danger);
  box-shadow: 0 0 0 3px rgba(230, 33, 41, 0.1);
}

.textarea-count {
  font-size: var(--font-size-xs);
  color: var(--color-text-tertiary);
  margin-top: var(--spacing-xs);
  text-align: right;
}

.textarea-error-text {
  font-size: var(--font-size-xs);
  color: var(--color-danger);
  margin-top: var(--spacing-xs);
}
</style>