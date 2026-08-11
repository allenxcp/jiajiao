<script setup lang="ts">
interface Option {
  value: string
  label: string
}

interface Props {
  modelValue?: string
  options?: Option[]
  label?: string
  disabled?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  options: () => [],
  label: '',
  disabled: false
})

const emit = defineEmits<{
  'update:modelValue': [value: string]
  change: [value: string]
}>()

function selectOption(value: string) {
  if (!props.disabled) {
    emit('update:modelValue', value)
    emit('change', value)
  }
}
</script>

<template>
  <div class="radio-group-wrapper">
    <label v-if="label" class="radio-group-label">{{ label }}</label>
    <div class="radio-group">
      <div
        v-for="option in options"
        :key="option.value"
        :class="['radio-item', { 'radio-item-active': option.value === modelValue, 'radio-item-disabled': disabled }]"
        @click="selectOption(option.value)"
      >
        <input type="radio" :value="option.value" :checked="option.value === modelValue" :disabled="disabled" />
        <span>{{ option.label }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.radio-group-wrapper {
  display: flex;
  flex-direction: column;
}

.radio-group-label {
  font-size: var(--font-size-base);
  font-weight: var(--font-weight-medium);
  color: var(--color-text-primary);
  margin-bottom: var(--spacing-sm);
}

.radio-group {
  display: flex;
  gap: var(--spacing-sm);
}

.radio-item {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--spacing-sm) 0;
  border: var(--border-width-default) solid var(--color-border-default);
  border-radius: var(--radius-lg);
  cursor: pointer;
  transition: all var(--transition-fast);
  background: #fff;
}

.radio-item span {
  font-size: var(--font-size-base);
  color: var(--color-text-secondary);
}

.radio-item:hover:not(.radio-item-disabled) {
  border-color: var(--color-border-focus);
}

.radio-item-active {
  border-color: var(--color-border-focus);
  background: var(--color-bg-active);
}

.radio-item-active span {
  color: var(--color-primary);
  font-weight: var(--font-weight-medium);
}

.radio-item-disabled {
  background: #F5F5F5;
  cursor: not-allowed;
  opacity: 0.5;
}

.radio-item input {
  display: none;
}
</style>