<script setup lang="ts">
import { ref, computed, watch, nextTick } from 'vue'

interface Option {
  value: string
  label: string
}

interface Props {
  modelValue?: string
  options?: Option[]
  placeholder?: string
  disabled?: boolean
  size?: 'sm' | 'md' | 'lg'
  label?: string
  error?: string
  required?: boolean
  hint?: string
}

const props = withDefaults(defineProps<Props>(), {
  options: () => [],
  placeholder: '请选择',
  disabled: false,
  size: 'md',
  label: '',
  error: '',
  required: false,
  hint: ''
})

const emit = defineEmits<{
  'update:modelValue': [value: string]
  change: [value: string]
}>()

const isOpen = ref(false)
const selectRef = ref<HTMLDivElement>()
const dropdownRef = ref<HTMLDivElement>()
const dropdownStyle = ref({})

const currentOption = computed(() => {
  return props.options.find(opt => opt.value === props.modelValue)
})

async function toggleDropdown() {
  if (!props.disabled) {
    isOpen.value = !isOpen.value
    if (isOpen.value && selectRef.value) {
      await nextTick()
      if (dropdownRef.value) {
        const rect = selectRef.value.getBoundingClientRect()
        const dropdownRect = dropdownRef.value.getBoundingClientRect()
        let top = rect.bottom + 4
        let left = rect.left
        
        if (top + dropdownRect.height > window.innerHeight) {
          top = rect.top - dropdownRect.height - 4
        }
        if (left + dropdownRect.width > window.innerWidth) {
          left = window.innerWidth - dropdownRect.width - 8
        }
        
        dropdownStyle.value = {
          top: `${top}px`,
          left: `${left}px`,
          minWidth: `${rect.width}px`
        }
      }
    }
  }
}

function selectOption(option: Option) {
  if (!props.disabled) {
    emit('update:modelValue', option.value)
    emit('change', option.value)
    isOpen.value = false
  }
}

function handleClickOutside(e: MouseEvent) {
  if (selectRef.value && !selectRef.value.contains(e.target as Node)) {
    isOpen.value = false
  }
}

watch(isOpen, (open) => {
  if (open) {
    document.addEventListener('click', handleClickOutside)
  } else {
    document.removeEventListener('click', handleClickOutside)
  }
})
</script>

<template>
  <div class="select-wrapper">
    <label v-if="label" class="select-label">{{ label }}<span v-if="required" class="select-required">*</span><span v-if="hint" class="select-hint">({{ hint }})</span></label>
    <div
      ref="selectRef"
      :class="[
        'select-container',
        `select-${size}`,
        { 'select-disabled': disabled, 'select-error': error, 'select-open': isOpen }
      ]"
      @click="toggleDropdown"
    >
      <span class="select-value">
        {{ currentOption?.label || placeholder }}
      </span>
      <span class="select-arrow">
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <polyline points="6 9 12 15 18 9"></polyline>
        </svg>
      </span>
      <div v-if="isOpen" ref="dropdownRef" class="select-dropdown" :style="dropdownStyle">
        <div
          v-for="option in options"
          :key="option.value"
          :class="['select-option', { 'select-option-active': option.value === modelValue }]"
          @click.stop="selectOption(option)"
        >
          {{ option.label }}
        </div>
      </div>
    </div>
    <span v-if="error" class="select-error-text">{{ error }}</span>
  </div>
</template>

<style scoped>
.select-wrapper {
  display: flex;
  flex-direction: column;
}

.select-label {
  font-size: var(--font-size-base);
  font-weight: var(--font-weight-medium);
  color: var(--color-text-primary);
  margin-bottom: var(--spacing-sm);
}

.select-container {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--spacing-sm) var(--spacing-md);
  border: var(--border-width-default) solid var(--color-border-default);
  border-radius: var(--radius-lg);
  font-family: var(--font-family-primary);
  font-size: var(--font-size-base);
  color: var(--color-text-primary);
  background: #fff;
  cursor: pointer;
  transition: border-color var(--transition-fast), box-shadow var(--transition-fast);
  box-sizing: border-box;
}

.select-container:hover:not(.select-disabled) {
  border-color: var(--color-border-focus);
}

.select-container:focus-within {
  border-color: var(--color-border-focus);
  box-shadow: 0 0 0 3px rgba(24, 144, 255, 0.1);
}

.select-value {
  flex: 1;
  text-align: left;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.select-container:not(.select-disabled) .select-value {
  color: var(--color-text-primary);
}

.select-container:not(.select-disabled):not(.select-open) .select-value {
  color: var(--color-text-placeholder);
}

.select-arrow {
  flex-shrink: 0;
  margin-left: var(--spacing-sm);
  color: var(--color-text-tertiary);
  transition: transform var(--transition-fast);
}

.select-open .select-arrow {
  transform: rotate(180deg);
}

.select-sm {
  padding: 6px var(--spacing-sm);
  font-size: var(--font-size-sm);
}

.select-md {
  padding: var(--spacing-sm) var(--spacing-md);
  font-size: var(--font-size-base);
}

.select-lg {
  padding: var(--spacing-md) var(--spacing-lg);
  font-size: var(--font-size-lg);
}

.select-disabled {
  background: #F5F5F5;
  color: var(--color-text-tertiary);
  cursor: not-allowed;
  border-color: var(--color-border-disabled);
}

.select-error {
  border-color: var(--color-danger);
}

.select-error:focus-within {
  border-color: var(--color-danger);
  box-shadow: 0 0 0 3px rgba(230, 33, 41, 0.1);
}

.select-error-text {
  font-size: var(--font-size-xs);
  color: var(--color-danger);
  margin-top: var(--spacing-xs);
}

.select-required {
  color: var(--color-danger);
  margin-left: 2px;
}

.select-hint {
  font-size: var(--font-size-sm);
  color: var(--color-text-tertiary);
  font-weight: var(--font-weight-normal);
  margin-left: 4px;
}

.select-dropdown {
  position: fixed;
  min-width: 200px;
  width: max-content;
  max-width: 320px;
  background: #fff;
  border: var(--border-width-default) solid var(--color-border-light);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-lg);
  z-index: 9999;
  max-height: 400px;
  overflow-y: auto;
}

.select-option {
  padding: var(--spacing-sm) var(--spacing-md);
  font-size: var(--font-size-base);
  color: var(--color-text-primary);
  cursor: pointer;
  transition: background-color var(--transition-fast);
}

.select-option:hover {
  background: var(--color-bg-hover);
}

.select-option-active {
  background: var(--color-bg-active);
  color: var(--color-primary);
  font-weight: var(--font-weight-medium);
}
</style>