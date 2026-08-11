<script setup lang="ts">
interface Props {
  variant?: 'primary' | 'danger' | 'default' | 'outline'
  size?: 'sm' | 'md' | 'lg'
  disabled?: boolean
  loading?: boolean
  type?: 'button' | 'submit' | 'reset'
}

withDefaults(defineProps<Props>(), {
  variant: 'primary',
  size: 'md',
  disabled: false,
  loading: false,
  type: 'button'
})

defineEmits<{
  click: [event: MouseEvent]
}>()
</script>

<template>
  <button
    :type="type"
    :class="[
      'btn',
      `btn-${variant}`,
      `btn-${size}`,
      { 'btn-disabled': disabled || loading, 'btn-loading': loading }
    ]"
    :disabled="disabled || loading"
    @click="$emit('click', $event)"
  >
    <span v-if="loading" class="btn-spinner"></span>
    <span class="btn-content">
      <slot></slot>
    </span>
  </button>
</template>

<style scoped>
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: var(--spacing-sm) var(--spacing-lg);
  border: var(--border-width-default) solid;
  border-radius: var(--radius-lg);
  font-family: var(--font-family-primary);
  font-size: var(--font-size-base);
  font-weight: var(--font-weight-medium);
  cursor: pointer;
  transition: all var(--transition-normal);
  white-space: nowrap;
}

.btn-primary {
  background: var(--color-primary);
  border-color: var(--color-primary);
  color: #fff;
}

.btn-primary:hover:not(.btn-disabled) {
  background: var(--color-primary-hover);
  border-color: var(--color-primary-hover);
}

.btn-danger {
  background: var(--color-danger);
  border-color: var(--color-danger);
  color: #fff;
}

.btn-danger:hover:not(.btn-disabled) {
  background: var(--color-danger-hover);
  border-color: var(--color-danger-hover);
}

.btn-default {
  background: #fff;
  border-color: var(--color-border-default);
  color: var(--color-text-secondary);
}

.btn-default:hover:not(.btn-disabled) {
  border-color: var(--color-primary);
  color: var(--color-primary);
}

.btn-outline {
  background: transparent;
  border-color: var(--color-border-default);
  color: var(--color-text-secondary);
}

.btn-outline:hover:not(.btn-disabled) {
  border-color: var(--color-primary);
  color: var(--color-primary);
}

.btn-sm {
  padding: 6px var(--spacing-md);
  font-size: var(--font-size-sm);
}

.btn-md {
  padding: var(--spacing-sm) var(--spacing-xl);
  font-size: var(--font-size-base);
}

.btn-lg {
  padding: var(--spacing-md) calc(var(--spacing-xl) * 2);
  font-size: var(--font-size-lg);
}

.btn-disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-loading {
  position: relative;
}

.btn-spinner {
  width: 16px;
  height: 16px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin-right: var(--spacing-sm);
}

.btn-danger .btn-spinner {
  border-color: rgba(255, 255, 255, 0.3);
  border-top-color: #fff;
}

.btn-default .btn-spinner,
.btn-outline .btn-spinner {
  border-color: rgba(0, 0, 0, 0.1);
  border-top-color: var(--color-text-secondary);
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.btn-content {
  display: flex;
  align-items: center;
}
</style>