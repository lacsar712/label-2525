import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { title: '登录' }
  },
  {
    path: '/',
    component: () => import('@/layout/MainLayout.vue'),
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '仪表盘', icon: 'Odometer' }
      },
      {
        path: 'users',
        name: 'UserList',
        component: () => import('@/views/users/UserList.vue'),
        meta: { title: '用户管理', icon: 'User', roles: ['admin'] }
      },
      {
        path: 'warehouses',
        name: 'WarehouseList',
        component: () => import('@/views/warehouses/WarehouseList.vue'),
        meta: { title: '仓库管理', icon: 'House' }
      },
      {
        path: 'products/categories',
        name: 'CategoryList',
        component: () => import('@/views/products/CategoryList.vue'),
        meta: { title: '商品分类', icon: 'Connection' }
      },
      {
        path: 'products/list',
        name: 'ProductList',
        component: () => import('@/views/products/ProductList.vue'),
        meta: { title: '商品管理', icon: 'Goods' }
      },
      {
        path: 'inventory',
        name: 'InventoryList',
        component: () => import('@/views/inventory/InventoryList.vue'),
        meta: { title: '库存查询', icon: 'Box' }
      },
      {
        path: 'inbound',
        name: 'InboundList',
        component: () => import('@/views/inbound/InboundList.vue'),
        meta: { title: '入库管理', icon: 'Download' }
      },
      {
        path: 'outbound',
        name: 'OutboundList',
        component: () => import('@/views/outbound/OutboundList.vue'),
        meta: { title: '出库管理', icon: 'Upload' }
      },
      {
        path: 'stock-check',
        name: 'StockCheckList',
        component: () => import('@/views/stock_check/StockCheckList.vue'),
        meta: { title: '库存盘点', icon: 'Finished' }
      },
      {
        path: 'profile',
        name: 'Profile',
        component: () => import('@/views/profile/Profile.vue'),
        meta: { title: '个人中心', hidden: true }
      }
    ]
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/dashboard'
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const userStore = useUserStore()
  const publicPages = ['/login']
  const authRequired = !publicPages.includes(to.path)

  if (authRequired && !userStore.token) {
    return next('/login')
  }

  if (userStore.token && to.path === '/login') {
    return next('/')
  }
  
  // 权限检查
  if (to.meta.roles && !to.meta.roles.includes(userStore.role)) {
    // 无权限，重定向到首页
    return next('/')
  }

  next()
})

export default router
