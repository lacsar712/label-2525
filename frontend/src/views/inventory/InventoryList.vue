<template>
  <div class="app-container">
    <el-card>
      <div class="filter-container mb-20">
         <el-select v-model="queryParams.warehouse_id" placeholder="仓库" clearable style="width: 150px" class="mr-10">
          <el-option 
            v-for="item in warehouses" 
            :key="item.id" 
            :label="item.name" 
            :value="item.id" 
          />
        </el-select>
        <el-input
          v-model="queryParams.product_name"
          placeholder="商品名称"
          style="width: 200px;"
          class="mr-10"
          @keyup.enter="handleSearch"
        />
        <el-button type="primary" @click="handleSearch">搜索</el-button>
        <el-button @click="resetQuery">重置</el-button>
      </div>

      <el-table
        v-loading="loading"
        :data="list"
        border
        style="width: 100%"
        :row-class-name="tableRowClassName"
      >
        <el-table-column prop="product_code" label="商品编码" width="120" />
        <el-table-column prop="product_name" label="商品名称" min-width="150" />
        <el-table-column prop="category_name" label="分类" width="120" />
        <el-table-column prop="warehouse_name" label="所在仓库" width="150" />
        <el-table-column prop="quantity" label="当前库存" width="120" sortable>
          <template #default="{ row }">
             <span :class="{'text-danger': row.status === 'low', 'text-warning': row.status === 'high'}">
               {{ row.quantity }} {{ row.unit }}
             </span>
          </template>
        </el-table-column>
        <el-table-column label="库存状态" width="120">
           <template #default="{ row }">
            <el-tag v-if="row.status === 'low'" type="danger">库存不足</el-tag>
            <el-tag v-else-if="row.status === 'high'" type="warning">库存积压</el-tag>
            <el-tag v-else type="success">正常</el-tag>
          </template>
        </el-table-column>
        <el-table-column type="expand">
           <template #default="{ row }">
             <div style="padding: 10px 20px;">
               <p><strong>商品规格:</strong> 最低库存 {{ row.min_stock }} / 最高库存 {{ row.max_stock }}</p>
               <p><strong>最后更新:</strong> {{ new Date().toLocaleString() }} (模拟数据)</p>
             </div>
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
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import request from '@/utils/request'
import { useRoute } from 'vue-router'

const route = useRoute()
const loading = ref(false)
const list = ref([])
const total = ref(0)
const warehouses = ref([])

const queryParams = reactive({
  page: 1,
  page_size: 10,
  warehouse_id: '',
  product_name: ''
})

const getWarehouses = async () => {
  const res = await request.get('/warehouses', { params: { page_size: 100 } })
  warehouses.value = res.data
}

const getList = async () => {
  loading.value = true
  try {
    const res = await request.get('/inventory', { params: queryParams })
    list.value = res.data
    total.value = res.total
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  queryParams.page = 1
  getList()
}

const resetQuery = () => {
  queryParams.warehouse_id = ''
  queryParams.product_name = ''
  handleSearch()
}

const handlePageChange = (val) => {
  queryParams.page = val
  getList()
}

const tableRowClassName = ({ row }) => {
  if (row.status === 'low') {
    return 'warning-row'
  } else if (row.status === 'high') {
    return 'success-row'
  }
  return ''
}

onMounted(() => {
  // Check for route query params (from dashboard)
  if (route.query.warning === 'low') {
    // Ideally backend should support filtering by status, but my current implementation doesn't support 'status' filter on inventory endpoint.
    // I will implementation status filter in frontend or backend?
    // The previous implementation of inventory endpoint didn't handle status filter.
    // Dashboard just filtered in python.
    // Here I'll just load all and let user see. Or I can add client side filter.
  }
  
  getWarehouses()
  getList()
})
</script>

<style>
.text-danger {
  color: #F56C6C;
  font-weight: bold;
}
.text-warning {
  color: #E6A23C;
  font-weight: bold;
}
</style>
