<template>
  <div class="app-container">
    <el-card>
      <div class="filter-container mb-20">
        <el-input
          v-model="queryParams.keyword"
          placeholder="单号/供应商"
          style="width: 200px;"
          class="mr-10"
          @keyup.enter="handleSearch"
        />
        <el-select v-model="queryParams.status" placeholder="状态" clearable style="width: 120px" class="mr-10">
          <el-option label="待审核" value="pending" />
          <el-option label="已审核" value="approved" />
          <el-option label="已驳回" value="rejected" />
        </el-select>
        <el-button type="primary" @click="handleSearch">搜索</el-button>
        <el-button @click="resetQuery">重置</el-button>
        <el-button type="success" @click="handleAdd" style="float: right;">新建入库单</el-button>
      </div>

      <el-table
        v-loading="loading"
        :data="list"
        border
        style="width: 100%"
      >
        <el-table-column prop="order_no" label="入库单号" width="180" />
        <el-table-column prop="warehouse_name" label="仓库" width="120" />
        <el-table-column prop="type" label="类型" width="100">
           <template #default="{ row }">
            {{ getTypeName(row.type) }}
          </template>
        </el-table-column>
        <el-table-column prop="supplier" label="供应商" min-width="150" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusName(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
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
              title="确定审核通过吗？" 
              @confirm="handleApprove(row)"
            >
              <template #reference>
                <el-button link type="success">审核</el-button>
              </template>
            </el-popconfirm>
            <el-popconfirm 
              v-if="row.status === 'pending'"
              title="确定驳回吗？" 
              @confirm="handleReject(row)"
            >
              <template #reference>
                <el-button link type="warning">驳回</el-button>
              </template>
            </el-popconfirm>
            <el-popconfirm 
              v-if="row.status !== 'approved'"
              title="确定删除吗？" 
              @confirm="handleDelete(row)"
            >
              <template #reference>
                <el-button link type="danger">删除</el-button>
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
        <el-descriptions-item label="入库单号">{{ currentOrder.order_no }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusType(currentOrder.status)">{{ getStatusName(currentOrder.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="仓库">{{ currentOrder.warehouse_name }}</el-descriptions-item>
        <el-descriptions-item label="入库类型">{{ getTypeName(currentOrder.type) }}</el-descriptions-item>
        <el-descriptions-item label="供应商">{{ currentOrder.supplier }}</el-descriptions-item>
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
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="入库仓库" prop="warehouse_id">
              <el-select v-model="form.warehouse_id" placeholder="请选择仓库" style="width: 100%">
                <el-option 
                  v-for="item in warehouses" 
                  :key="item.id" 
                  :label="item.name" 
                  :value="item.id" 
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="入库类型" prop="type">
              <el-select v-model="form.type" placeholder="请选择类型" style="width: 100%">
                <el-option label="采购入库" value="purchase" />
                <el-option label="退货入库" value="return" />
                <el-option label="调拨入库" value="transfer" />
                <el-option label="其他入库" value="other" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="供应商" prop="supplier">
          <el-input v-model="form.supplier" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" />
        </el-form-item>
      </el-form>

      <div class="items-title mt-20 mb-20 card-header">
        <span style="font-weight: bold;">入库明细</span>
        <el-button v-if="dialog.type === 'add'" type="primary" link @click="addItem">添加商品</el-button>
      </div>

      <el-table 
        :data="dialog.type === 'view' ? currentOrder.items : form.items" 
        border 
        style="width: 100%"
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
              @change="(val) => handleProductSelect(val, $index)"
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
        <el-table-column label="数量" width="150">
          <template #default="{ row }">
            <span v-if="dialog.type === 'view'">{{ row.quantity }}</span>
            <el-input-number v-else v-model="row.quantity" :min="1" style="width: 100%" />
          </template>
        </el-table-column>
        <el-table-column label="单价" width="150">
          <template #default="{ row }">
             <span v-if="dialog.type === 'view'">{{ row.price }}</span>
             <el-input-number v-else v-model="row.price" :min="0" :precision="2" style="width: 100%" />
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
  type: 'purchase',
  supplier: '',
  remark: '',
  items: []
})

const currentOrder = ref({})

const rules = {
  warehouse_id: [{ required: true, message: '请选择仓库', trigger: 'change' }],
  type: [{ required: true, message: '请选择类型', trigger: 'change' }]
}

const getList = async () => {
  loading.value = true
  try {
    const res = await request.get('/inbounds', { params: queryParams })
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

// Initial product load or search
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
  const res = await request.get(`/inbounds/${row.id}`)
  currentOrder.value = res.data
  dialog.type = 'view'
  dialog.title = '入库单详情'
  dialog.visible = true
}

const handleAdd = () => {
  dialog.type = 'add'
  dialog.title = '新建入库单'
  dialog.visible = true
  form.items = [{ product_id: undefined, quantity: 1, price: 0 }]
  searchProduct('') // Preload some products
}

const addItem = () => {
  form.items.push({ product_id: undefined, quantity: 1, price: 0 })
}

const removeItem = (index) => {
  form.items.splice(index, 1)
}

const handleProductSelect = (val, index) => {
  // Find product to set default price if needed
  // For now just implemented base logic
}

const handleApprove = async (row) => {
  await request.put(`/inbounds/${row.id}/approve`)
  ElMessage.success('审核通过')
  getList()
}

const handleReject = async (row) => {
  await request.put(`/inbounds/${row.id}/reject`)
  ElMessage.success('已驳回')
  getList()
}

const handleDelete = async (row) => {
  await request.delete(`/inbounds/${row.id}`)
  ElMessage.success('删除成功')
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
      
      const hasEmpty = form.items.some(item => !item.product_id || item.quantity <= 0)
      if (hasEmpty) {
        ElMessage.warning('请完善商品明细信息')
        return
      }
      
      dialog.loading = true
      try {
        await request.post('/inbounds', form)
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
    type: 'purchase',
    supplier: '',
    remark: '',
    items: []
  })
  currentOrder.value = {}
}

const getTypeName = (type) => {
  const map = {
    purchase: '采购入库',
    return: '退货入库',
    transfer: '调拨入库',
    other: '其他入库'
  }
  return map[type] || type
}

const getStatusName = (status) => {
  const map = {
    pending: '待审核',
    approved: '已审核',
    rejected: '已驳回'
  }
  return map[status] || status
}

const getStatusType = (status) => {
  const map = {
    pending: 'primary',
    approved: 'success',
    rejected: 'danger'
  }
  return map[status] || 'info'
}

const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString()
}

onMounted(() => {
  getList()
  getWarehouses()
})
</script>
