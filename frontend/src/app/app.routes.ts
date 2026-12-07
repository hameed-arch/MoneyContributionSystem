import { Routes } from '@angular/router';
import { Dashboard } from './pages/dashboard/dashboard';
import { Members } from './pages/members/members';
import { Contributions } from './pages/contributions/contributions';
import { PaymentRecords } from './pages/payment-records/payment-records';
import { SelavuPage } from './pages/selavu/selavu';
import { StatementsPage } from './pages/statements/statements';

export const routes: Routes = [
  {
    path: '',
    redirectTo: 'dashboard',
    pathMatch: 'full'
  },
  {
    path: 'dashboard',
    component: Dashboard
  },
  {
    path: 'members',
    component: Members
  },
  {
    path: 'contributions',
    component: Contributions
  },
  {
    path: 'payment-records',
    component: PaymentRecords
  },
  {
    path: 'selavu',
    component: SelavuPage
  },
  {
    path: 'statements',
    component: StatementsPage
  }
];
