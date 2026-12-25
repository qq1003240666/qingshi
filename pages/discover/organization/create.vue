<template>
	<OrgFormDialog standalone mode="create" :visible="visible" @success="created" @update:visible="close" />
</template>

<script setup>
import { ref, getCurrentInstance } from 'vue'
import { onReady } from '@dcloudio/uni-app'
import OrgFormDialog from './components/OrgFormDialog.vue'

const page = getCurrentInstance().proxy
const visible = ref(false)
onReady(() => { visible.value = true })
function created() {
	page.getOpenerEventChannel?.()?.emit('created')
}
function close(value) {
	if (value || !visible.value) return
	visible.value = false
	if (getCurrentPages().length > 1) uni.navigateBack()
	else uni.redirectTo({ url: '/pages/discover/organization/list' })
}
</script>
