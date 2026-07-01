<template>
  <div class="app-container">
    <el-row :gutter="20">
      <el-col :span="8">
        <el-card class="box-card">
          <template #header>
            <div class="card-header">
              <span>个人信息</span>
            </div>
          </template>
          <div class="user-profile">
            <div class="avatar-container text-center mb-20">
              <el-avatar :size="100" :src="userInfo.avatar" icon="UserFilled" />
            </div>
            <ul class="user-info-list">
              <li>
                <div class="label"> 用户名</div>
                <div class="value">{{ userInfo.username }}</div>
              </li>
              <li>
                <div class="label"> 角色</div>
                <div class="value">{{ getRoleName(userInfo.role) }}</div>
              </li>
              <li>
                <div class="label"> 创建时间</div>
                <div class="value">{{ userInfo.created_at ? new Date(userInfo.created_at).toLocaleDateString() : '-' }}</div>
              </li>
            </ul>
          </div>
        </el-card>
      </el-col>
      <el-col :span="16">
        <el-card>
          <el-tabs v-model="activeTab">
            <el-tab-pane label="基本资料" name="info">
              <el-form ref="infoFormRef" :model="infoForm" :rules="infoRules" label-width="80px">
                <el-form-item label="昵称" prop="nickname">
                  <el-input v-model="infoForm.nickname" />
                </el-form-item>
                <el-form-item label="手机号" prop="phone">
                  <el-input v-model="infoForm.phone" />
                </el-form-item>
                <el-form-item label="邮箱" prop="email">
                  <el-input v-model="infoForm.email" />
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" @click="updateInfo" :loading="loading">保存修改</el-button>
                </el-form-item>
              </el-form>
            </el-tab-pane>
            <el-tab-pane label="修改密码" name="password">
              <el-form ref="pwdFormRef" :model="pwdForm" :rules="pwdRules" label-width="80px">
                <el-form-item label="旧密码" prop="old_password">
                  <el-input v-model="pwdForm.old_password" type="password" show-password />
                </el-form-item>
                <el-form-item label="新密码" prop="new_password">
                  <el-input v-model="pwdForm.new_password" type="password" show-password />
                </el-form-item>
                <el-form-item label="确认密码" prop="confirm_password">
                  <el-input v-model="pwdForm.confirm_password" type="password" show-password />
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" @click="updatePwd" :loading="loading">修改密码</el-button>
                </el-form-item>
              </el-form>
            </el-tab-pane>
          </el-tabs>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'
import request from '@/utils/request'

const userStore = useUserStore()
const userInfo = ref({})
const activeTab = ref('info')
const loading = ref(false)
const infoFormRef = ref(null)
const pwdFormRef = ref(null)

const infoForm = reactive({
  nickname: '',
  phone: '',
  email: ''
})

const pwdForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: ''
})

const infoRules = {
  nickname: [{ max: 20, message: '长度最大 20 个字符', trigger: 'blur' }],
  email: [{ type: 'email', message: '请输入正确的邮箱地址', trigger: 'blur' }]
}

const pwdRules = {
  old_password: [{ required: true, message: '请输入旧密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '长度至少 6 个字符', trigger: 'blur' }
  ],
  confirm_password: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    {
      validator: (rule, value, callback) => {
        if (value !== pwdForm.new_password) {
          callback(new Error('两次输入密码不一致'))
        } else {
          callback()
        }
      },
      trigger: 'blur'
    }
  ]
}

const getUserInfo = async () => {
  const res = await request.get('/auth/me')
  userInfo.value = res.data
  infoForm.nickname = res.data.nickname
  infoForm.phone = res.data.phone
  infoForm.email = res.data.email
}

const updateInfo = async () => {
  if (!infoFormRef.value) return
  await infoFormRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        await userStore.updateProfile(infoForm)
        ElMessage.success('个人信息保存成功')
        getUserInfo()
      } finally {
        loading.value = false
      }
    }
  })
}

const updatePwd = async () => {
  if (!pwdFormRef.value) return
  await pwdFormRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        await userStore.changePassword({
          old_password: pwdForm.old_password,
          new_password: pwdForm.new_password
        })
        ElMessage.success('密码修改成功，请重新登录')
        userStore.logout()
        location.reload()
      } finally {
        loading.value = false
      }
    }
  })
}

const getRoleName = (role) => {
  const map = {
    admin: '管理员',
    warehouse: '仓管员',
    user: '普通用户'
  }
  return map[role] || role
}

onMounted(() => {
  getUserInfo()
})
</script>

<style scoped lang="scss">
.user-info-list {
  list-style: none;
  padding: 0;
  
  li {
    border-bottom: 1px solid #f0f2f5;
    padding: 11px 0;
    font-size: 13px;
    display: flex;
    justify-content: space-between;
    
    .label {
      color: #909399;
    }
    
    .value {
      color: #606266;
    }
  }
}
</style>
