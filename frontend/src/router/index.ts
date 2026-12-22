import { createRouter, createWebHistory } from 'vue-router'

import OnboardingView from '@/views/OnboardingView.vue'
import PortfolioDetailView from '@/views/PortfolioDetailView.vue'
import PortfolioListView from '@/views/PortfolioListView.vue'

export const routes = [
  { path: '/', name: 'portfolios', component: PortfolioListView },
  { path: '/portfolios/:id', name: 'portfolio', component: PortfolioDetailView, props: true },
  {
    path: '/portfolios/:id/onboarding',
    name: 'onboarding',
    component: OnboardingView,
    props: true,
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

export const router = createRouter({ history: createWebHistory(), routes })
