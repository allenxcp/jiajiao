<script setup lang="ts">
interface Props {
  modelValue?: string[]
  options?: string[]
  label?: string
  max?: number
  required?: boolean
  hint?: string
}

const props = withDefaults(defineProps<Props>(), {
  modelValue: () => [],
  options: () => [],
  label: '',
  max: 0,
  required: false,
  hint: ''
})

const emit = defineEmits<{
  'update:modelValue': [value: string[]]
  change: [value: string[]]
}>()

function toggleTag(tag: string) {
  const current = [...props.modelValue]
  const index = current.indexOf(tag)
  
  if (index > -1) {
    current.splice(index, 1)
  } else if (props.max === 0 || current.length < props.max) {
    current.push(tag)
  }
  
  emit('update:modelValue', current)
  emit('change', current)
}
</script>

<template>
  <div class="tag-wrapper">
    <label v-if="label" class="tag-label">{{ label }}<span v-if="required" class="tag-required">*</span><span v-if="hint" class="tag-hint">({{ hint }})</span></label>
    <div class="tag-group">
      <div
        v-for="option in options"
        :key="option"
        :class="['tag', { 'tag-selected': modelValue.includes(option) }]"
        @click="toggleTag(option)"
      >
        {{ option }}
      </div>
    </div>
  </div>
</template>

<style scoped>
.tag-wrapper {
  display: flex;
  flex-direction: column;
}

.tag-label {
  font-size: var(--font-size-base);
  font-weight: var(--font-weight-medium);
  color: var(--color-text-primary);
  margin-bottom: var(--spacing-sm);
}

.tag-required {
  color: var(--color-danger);
  margin-left: 2px;
}

.tag-hint {
  font-size: var(--font-size-sm);
  color: var(--color-text-tertiary);
  font-weight: var(--font-weight-normal);
  margin-left: 4px;
}

.tag-group {
  display: flex;
  flex-wrap: wrap;
  gap: var(--spacing-sm);
}

.tag {
  padding: var(--spacing-xs) var(--spacing-md);
  border: var(--border-width-default) solid var(--color-border-default);
  border-radius: var(--radius-md);
  font-size: var(--font-size-sm);
  color: var(--color-text-secondary);
  cursor: pointer;
  transition: all var(--transition-fast);
  background: #fff;
}

.tag:hover {
  border-color: var(--color-border-focus);
  color: var(--color-primary);
}

.tag-selected {
  border-color: var(--color-border-focus);
  background: var(--color-bg-active);
  color: var(--color-primary);
  font-weight: var(--font-weight-medium);
}
</style>