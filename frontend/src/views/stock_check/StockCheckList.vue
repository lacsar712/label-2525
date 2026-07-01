<template>
  <div class="app-container">
    <el-card>
      <div class="filter-container mb-20">
        <el-input
          v-model="queryParams.keyword"
          placeholder="单号"
          style="width: 200px;"
          class="mr-10"
          @keyup.enter="handleSearch"
        />
        <el-select v-model="queryParams.status" placeholder="状态" clearable style="width: 120px" class="mr-10">
          <el-option label="进行中" value="pending" />
          <el-option label="已完成" value="completed" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
        <el-button type="primary" @click="handleSearch">搜索</el-button>
        <el-button @click="resetQuery">重置</el-button>
        <el-button type="success" @click="handleAdd" style="float: right;">新建盘点</el-button>
      </div>

      <el-table
        v-loading="loading"
        :data="list"
        border
        style="width: 100%"
      >
        <el-table-column prop="order_no" label="盘点单号" width="180" />
        <el-table-column prop="warehouse_name" label="仓库" width="120" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusName(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="remark" label="备注" min-width="150" />
        <el-table-column prop="operator_name" label="经办人" width="100" />
        <el-table-column prop="created_at" label="创建时间" width="160">
           <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="250" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="handleView(row)">详情</el-button>
            <el-popconfirm 
              v-if="row.status === 'pending'"
              title="确定完成盘点并更新库存吗？" 
              @confirm="handleComplete(row)"
            >
              <template #reference>
                <el-button link type="success">完成盘点</el-button>
              </template>
            </el-popconfirm>
            <el-popconfirm 
              v-if="row.status === 'pending'"
              title="确定取消盘点吗？" 
              @confirm="handleCancel(row)"
            >
              <template #reference>
                <el-button link type="warning">取消</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-container">
        <el-pagination
          v-model:current-page="queryParams.page"
          v-model:page-size="queryParams.page_size"
          :page-sizes="[10, 20, 30, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          :total="total"
          @size-change="handleSearch"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>

    <!-- 新建/详情对话框 -->
    <el-dialog
      :title="dialog.title"
      v-model="dialog.visible"
      width="800px"
      @close="resetForm"
    >
      <el-descriptions v-if="dialog.type === 'view'" border :column="2" class="mb-20">
        <el-descriptions-item label="盘点单号">{{ currentOrder.order_no }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusType(currentOrder.status)">{{ getStatusName(currentOrder.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="仓库">{{ currentOrder.warehouse_name }}</el-descriptions-item>
        <el-descriptions-item label="经办人">{{ currentOrder.operator_name }}</el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ currentOrder.remark }}</el-descriptions-item>
      </el-descriptions>

      <el-form
        v-else
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="80px"
      >
        <el-form-item label="盘点仓库" prop="warehouse_id">
          <el-select v-model="form.warehouse_id" placeholder="请选择仓库" style="width: 100%">
            <el-option 
              v-for="item in warehouses" 
              :key="item.id" 
              :label="item.name" 
              :value="item.id" 
            />
          </el-select>
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" />
        </el-form-item>
      </el-form>

      <div class="items-title mt-20 mb-20 card-header">
        <span style="font-weight: bold;">盘点明细</span>
        <el-button v-if="dialog.type === 'add'" type="primary" link @click="addItem">添加商品</el-button>
      </div>

      <el-table 
        :data="dialog.type === 'view' ? currentOrder.items : form.items" 
        border 
        style="width: 100%"
        :row-class-name="tableRowClassName"
      >
        <el-table-column label="商品" min-width="200">
           <template #default="{ row, $index }">
            <span v-if="dialog.type === 'view'">{{ row.product_name }} ({{ row.product_code }})</span>
            <el-select 
              v-else
              v-model="row.product_id" 
              placeholder="请选择商品" 
              filterable 
              remote
              :remote-method="searchProduct"
              :loading="productLoading"
              style="width: 100%"
            >
              <el-option 
                v-for="item in productList" 
                :key="item.id" 
                :label="`${item.name} (${item.code})`" 
                :value="item.id" 
              />
            </el-select>
          </template>
        </el-table-column>
        <el-table-column v-if="dialog.type === 'view'" label="系统库存" width="120" prop="system_qty" />
        <el-table-column label="实盘数量" width="150" prop="actual_qty">
          <template #default="{ row }">
             <span v-if="dialog.type === 'view'">{{ row.actual_qty }}</span>
             <el-input-number v-else v-model="row.actual_qty" :min="0" style="width: 100%" />
          </template>
        </el-table-column>
        <el-table-column v-if="dialog.type === 'view'" label="盈亏数量" width="120" prop="diff_qty">
           <template #default="{ row }">
             <span :class="{'text-danger': row.diff_qty < 0, 'text-success': row.diff_qty > 0}">
               {{ row.diff_qty > 0 ? '+' : '' }}{{ row.diff_qty }}
             </span>
           </template>
        </el-table-column>
         <el-table-column v-if="dialog.type === 'add'" label="操作" width="80" align="center">
          <template #default="{ $index }">
             <el-button type="danger" link @click="removeItem($index)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <template #footer>
        <span class="dialog-footer">
          <el-button @click="dialog.visible = false">关闭</el-button>
          <el-button v-if="dialog.type === 'add'" type="primary" @click="submitForm" :loading="dialog.loading">提交</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import request from '@/utils/request'
import { ElMessage } from 'element-plus'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const warehouses = ref([])
const productList = ref([]) // For search
const productLoading = ref(false)
const formRef = ref(null)

const queryParams = reactive({
  page: 1,
  page_size: 10,
  keyword: '',
  status: ''
})

const dialog = reactive({
  visible: false,
  title: '',
  type: 'add',
  loading: false
})

const form = reactive({
  warehouse_id: undefined,
  remark: '',
  items: []
})

const currentOrder = ref({})

const rules = {
  warehouse_id: [{ required: true, message: '请选择仓库', trigger: 'change' }]
}

const getList = async () => {
  loading.value = true
  try {
    const res = await request.get('/stock-checks', { params: queryParams })
    list.value = res.data
    total.value = res.total
  } finally {
    loading.value = false
  }
}

const getWarehouses = async () => {
  const res = await request.get('/warehouses', { params: { page_size: 100 } })
  warehouses.value = res.data
}

const searchProduct = async (query = '') => {
  productLoading.value = true
  try {
    const res = await request.get('/products', { 
      params: { 
        page_size: 20, 
        keyword: query 
      } 
    })
    productList.value = res.data
  } finally {
    productLoading.value = false
  }
}

const handleSearch = () => {
  queryParams.page = 1
  getList()
}

const resetQuery = () => {
  queryParams.keyword = ''
  queryParams.status = ''
  handleSearch()
}

const handlePageChange = (val) => {
  queryParams.page = val
  getList()
}

const handleView = async (row) => {
  const res = await request.get(`/stock-checks/${row.id}`)
  currentOrder.value = res.data
  dialog.type = 'view'
  dialog.title = '盘点单详情'
  dialog.visible = true
}

const handleAdd = () => {
  dialog.type = 'add'
  dialog.title = '新建盘点单'
  dialog.visible = true
  form.items = [{ product_id: undefined, actual_qty: 0 }]
  searchProduct('')
}

const addItem = () => {
  form.items.push({ product_id: undefined, actual_qty: 0 })
}

const removeItem = (index) => {
  form.items.splice(index, 1)
}

const handleComplete = async (row) => {
  await request.put(`/stock-checks/${row.id}/complete`)
  ElMessage.success('盘点完成')
  getList()
}

const handleCancel = async (row) => {
  await request.put(`/stock-checks/${row.id}/cancel`)
  ElMessage.success('已取消')
  getList()
}

const submitForm = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (valid) {
      if (form.items.length === 0) {
        ElMessage.warning('请添加商品明细')
        return
      }
      
      const hasEmpty = form.items.some(item => !item.product_id)
      if (hasEmpty) {
        ElMessage.warning('请选择商品')
        return
      }
      
      dialog.loading = true
      try {
        await request.post('/stock-checks', form)
        ElMessage.success('创建成功')
        dialog.visible = false
        getList()
      } finally {
        dialog.loading = false
      }
    }
  })
}

const resetForm = () => {
  formRef.value?.resetFields()
  Object.assign(form, {
    warehouse_id: undefined,
    remark: '',
    items: []
  })
  currentOrder.value = {}
}

const getStatusName = (status) => {
  const map = {
    pending: '进行中',
    completed: '已完成',
    cancelled: '已取消'
  }
  return map[status] || status
}

const getStatusType = (status) => {
  const map = {
    pending: 'primary',
    completed: 'success',
    cancelled: 'info'
  }
  return map[status] || 'info'
}

const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString()
}

const tableRowClassName = ({ row }) => {
  if (dialog.type === 'view' && row.diff_qty !== 0) {
    return 'warning-row' 
  }
  return ''
}

onMounted(() => {
  getList()
  getWarehouses()
})
</script>

<style scoped>
.text-danger {
  color: #F56C6C;
}
.text-success {
  color: #67C23A;
}
</style>
