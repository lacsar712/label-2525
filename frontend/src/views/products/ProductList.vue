<template>
  <div class="app-container">
    <el-card>
      <div class="filter-container mb-20">
        <el-input
          v-model="queryParams.keyword"
          placeholder="搜索商品名称/编码"
          style="width: 200px;"
          class="mr-10"
          @keyup.enter="handleSearch"
        />
        <el-select v-model="queryParams.category_id" placeholder="商品分类" clearable style="width: 150px" class="mr-10">
          <el-option 
            v-for="item in categories" 
            :key="item.id" 
            :label="item.name" 
            :value="item.id" 
          />
        </el-select>
        <el-button type="primary" @click="handleSearch">搜索</el-button>
        <el-button @click="resetQuery">重置</el-button>
        <el-button type="success" @click="handleAdd" style="float: right;">新增商品</el-button>
      </div>

      <el-table
        v-loading="loading"
        :data="list"
        border
        style="width: 100%"
      >
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="code" label="商品编码" width="120" />
        <el-table-column prop="name" label="商品名称" min-width="150" />
        <el-table-column prop="category_name" label="分类" width="120" />
        <el-table-column prop="unit" label="单位" width="80" />
        <el-table-column prop="price" label="单价" width="100">
           <template #default="{ row }">
            ¥{{ row.price }}
          </template>
        </el-table-column>
        <el-table-column label="库存预警" width="150" align="center">
          <template #default="{ row }">
            {{ row.min_stock }} - {{ row.max_stock }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'danger'">
              {{ row.status === 'active' ? '上架' : '下架' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="handleEdit(row)">编辑</el-button>
            <el-popconfirm title="确定要删除该商品吗？" @confirm="handleDelete(row)">
               <template #reference>
                <el-button type="danger" link>删除</el-button>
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

    <el-dialog
      :title="dialog.title"
      v-model="dialog.visible"
      width="600px"
      @close="resetForm"
    >
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="100px"
      >
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="商品编码" prop="code">
              <el-input v-model="form.code" :disabled="dialog.type === 'edit'" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
             <el-form-item label="商品名称" prop="name">
              <el-input v-model="form.name" />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="商品分类" prop="category_id">
              <el-select v-model="form.category_id" placeholder="请选择" style="width: 100%">
                <el-option 
                  v-for="item in categories" 
                  :key="item.id" 
                  :label="item.name" 
                  :value="item.id" 
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="计量单位" prop="unit">
              <el-input v-model="form.unit" placeholder="如: 个、箱、台" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
             <el-form-item label="标准单价" prop="price">
              <el-input-number v-model="form.price" :min="0" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
           <el-col :span="12">
            <el-form-item label="状态" prop="status">
               <el-radio-group v-model="form.status">
                <el-radio label="active">上架</el-radio>
                <el-radio label="disabled">下架</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
           <el-col :span="12">
            <el-form-item label="最低库存" prop="min_stock">
              <el-input-number v-model="form.min_stock" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="最高库存" prop="max_stock">
              <el-input-number v-model="form.max_stock" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="dialog.visible = false">取消</el-button>
          <el-button type="primary" @click="submitForm" :loading="dialog.loading">确定</el-button>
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
const categories = ref([])
const formRef = ref(null)

const queryParams = reactive({
  page: 1,
  page_size: 10,
  keyword: '',
  category_id: ''
})

const dialog = reactive({
  visible: false,
  title: '',
  type: 'add',
  loading: false
})

const form = reactive({
  id: undefined,
  name: '',
  code: '',
  category_id: '',
  unit: '',
  price: 0,
  min_stock: 0,
  max_stock: 100,
  status: 'active'
})

const rules = {
  name: [{ required: true, message: '请输入商品名称', trigger: 'blur' }],
  code: [{ required: true, message: '请输入商品编码', trigger: 'blur' }],
  category_id: [{ required: true, message: '请选择分类', trigger: 'change' }],
  unit: [{ required: true, message: '请输入单位', trigger: 'blur' }]
}

const getCategories = async () => {
  const res = await request.get('/categories', { params: { page_size: 100 } })
  categories.value = res.data
}

const getList = async () => {
  loading.value = true
  try {
    const res = await request.get('/products', { params: queryParams })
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
  queryParams.keyword = ''
  queryParams.category_id = ''
  handleSearch()
}

const handlePageChange = (val) => {
  queryParams.page = val
  getList()
}

const handleAdd = () => {
  dialog.type = 'add'
  dialog.title = '新增商品'
  dialog.visible = true
}

const handleEdit = (row) => {
  dialog.type = 'edit'
  dialog.title = '编辑商品'
  dialog.visible = true
  Object.assign(form, row)
}

const handleDelete = async (row) => {
  await request.delete(`/products/${row.id}`)
  ElMessage.success('删除成功')
  getList()
}

const submitForm = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (valid) {
      dialog.loading = true
      try {
        if (dialog.type === 'add') {
          await request.post('/products', form)
          ElMessage.success('新增成功')
        } else {
          await request.put(`/products/${form.id}`, form)
          ElMessage.success('修改成功')
        }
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
    id: undefined,
    name: '',
    code: '',
    category_id: '',
    unit: '',
    price: 0,
    min_stock: 0,
    max_stock: 100,
    status: 'active'
  })
}

onMounted(() => {
  getCategories()
  getList()
})
</script>
